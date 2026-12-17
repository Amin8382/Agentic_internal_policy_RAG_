"""Load reviewed policies, retain citations, and exclude inactive versions."""
import hashlib
import json
import re
from datetime import date
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def load_policies(data_dir: Path = DATA, as_of: date | None = None):
    """Return current metadata and chunks. Rebuilding removes obsolete content.

    Markdown is split by ## section. PDF is split by page, then by characters.
    One policy ID may have multiple versions, but never overlapping active ones.
    Metadata is curated by a person; the LLM does not invent policy versions.
    """
    today = as_of or date.today()
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    policies, chunks = {}, []
    splitter = RecursiveCharacterTextSplitter(chunk_size=850, chunk_overlap=100)
    for item in manifest:
        if item["status"] != "active" or date.fromisoformat(item["effective_from"]) > today:
            continue
        if item.get("effective_until") and today >= date.fromisoformat(item["effective_until"]):
            continue  # effective_until is exclusive
        policy_id = item["policy_id"]
        if policy_id in policies:
            raise ValueError(f"Overlapping active versions for {policy_id}")
        path = (data_dir / item["file"]).resolve()
        if not path.is_relative_to(data_dir.resolve()):
            raise ValueError("Policy file must stay inside the data directory")
        metadata = {**item, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        policies[policy_id] = metadata
        if path.suffix.lower() == ".pdf":
            from pypdf import PdfReader
            pages = [(f"page-{i}", page.extract_text() or "", i)
                     for i, page in enumerate(PdfReader(path).pages, 1)]
        elif path.suffix.lower() == ".md":
            text = path.read_text(encoding="utf-8")
            # The title/preamble is not a policy rule. Each ## block is a unit.
            blocks = re.split(r"(?m)^## ", text)[1:]
            pages = [(block.split("\n", 1)[0].strip(), block, None) for block in blocks]
        else:
            raise ValueError(f"Unsupported policy file: {path.name}")
        count = 0
        for section, text, page in pages:
            slug = re.sub(r"[^a-z0-9]+", "-", section.lower()).strip("-")
            section_id = f"{policy_id}:{slug}"
            for part, content in enumerate(splitter.split_text(text)):
                chunk_id = f"{policy_id}@{item['version']}:{slug}:{part}"
                chunks.append(Document(page_content=content, metadata={
                    **metadata, "section": section, "section_id": section_id,
                    "page": page, "chunk_id": chunk_id,
                }))
                count += 1
        if not count:
            raise ValueError(f"No text in {path.name}; OCR scanned PDFs before ingestion")
    if not chunks:
        raise ValueError("No active policy text found")
    return policies, chunks
