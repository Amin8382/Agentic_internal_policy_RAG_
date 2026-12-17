"""Install PolicyDesk in its own environment without changing global Python."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args: str) -> None:
    subprocess.run([str(PYTHON), *args], cwd=ROOT, check=True)


def main() -> int:
    if sys.version_info[:2] not in ((3, 11), (3, 12)):
        print("Use Python 3.12 (preferred) or 3.11 for this project.", flush=True)
        return 1
    os.chdir(ROOT)
    print("PolicyDesk setup: application, semantic retrieval, and RAGAS.", flush=True)
    print("The first installation downloads packages and can take several minutes.", flush=True)
    if not PYTHON.exists():
        if VENV.exists():
            print("An incomplete or incompatible .venv already exists. It has been preserved.")
            print("Rename that folder to .venv-backup, then run setup again.")
            return 1
        print("Creating the project's .venv...", flush=True)
        venv.EnvBuilder(with_pip=True).create(VENV)
    else:
        print("Using the existing project .venv; it will not be recreated.", flush=True)

    info = json.loads(subprocess.check_output(
        [str(PYTHON), "-c", "import json,sys; print(json.dumps({'version': list(sys.version_info[:2]), 'venv': sys.prefix != sys.base_prefix}))"],
        cwd=ROOT, text=True,
    ))
    if not info["venv"] or info["version"] not in ([3, 11], [3, 12]):
        print("The existing .venv is not a Python 3.11/3.12 virtual environment.")
        print("It has been preserved. Rename it to .venv-backup, then run setup again.")
        return 1

    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
        print("Created .env from the example. No API key is required for search.", flush=True)
    else:
        print("Preserved your existing .env settings.", flush=True)

    run("-m", "pip", "--require-virtualenv", "install", "--upgrade", "pip")
    torch_available = subprocess.run(
        [str(PYTHON), "-c", "from importlib.util import find_spec; raise SystemExit(0 if find_spec('torch') else 1)"],
        cwd=ROOT, check=False,
    ).returncode == 0
    if not torch_available:
        print("Installing CPU PyTorch inside .venv; the small policy corpus does not need CUDA.", flush=True)
        run("-m", "pip", "--require-virtualenv", "install", "torch==2.15.0", "--index-url", "https://download.pytorch.org/whl/cpu")
    else:
        print("Keeping the existing project PyTorch installation.", flush=True)

    # Preserve an existing compatible torch build (including CUDA builds).
    # A version conflict should stop setup instead of replacing it silently.
    torch_version = subprocess.check_output(
        [str(PYTHON), "-c", "from importlib.metadata import version; print(version('torch'))"],
        cwd=ROOT, text=True,
    ).strip()
    with tempfile.TemporaryDirectory(prefix="policydesk-install-") as directory:
        constraint = Path(directory) / "keep-torch.txt"
        constraint.write_text(f"torch=={torch_version}\n", encoding="utf-8")
        run("-m", "pip", "--require-virtualenv", "install", "-r", "requirements-ragas.txt", "-c", str(constraint))
    run("-m", "pip", "check")
    run("-c", "import streamlit, mcp, ragas, langchain_huggingface; print('Application, MCP, semantic retrieval and RAGAS imports passed.')")
    print("\nSetup complete. Double-click 2-START.cmd to open PolicyDesk.", flush=True)
    print("For generated answers: open .env in Notepad, add GROQ_API_KEY, save, then restart.", flush=True)
    print("Keep the key private. Never paste it into a message or commit .env.", flush=True)
    print("The first semantic launch downloads MiniLM. BM25 remains available if that fails.", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nSetup cancelled. Run 1-SETUP.cmd again to resume.", flush=True)
        raise SystemExit(130)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"\nSetup failed ({type(exc).__name__}). Review the error above, then rerun 1-SETUP.cmd.", flush=True)
        raise SystemExit(1)
