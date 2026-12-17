"""Course-style Qdrant dense retrieval plus a small BM25 comparison."""
import os
import re
from typing import Literal

from rank_bm25 import BM25Okapi
from policydesk.documents import DATA, load_policies

Method = Literal["bm25", "dense", "hybrid"]
STOP = set("a an the is are was were be been to of for on in at by it this that can could do does i we you our your and or with me my how what when which who please".split())


def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


class PolicyIndex:
    def __init__(self, data_dir=DATA, dense=False, embeddings=None, as_of=None):
        self.policies, self.chunks = load_policies(data_dir, as_of=as_of)
        self.by_id = {d.metadata["chunk_id"]: d for d in self.chunks}
        self.bm25 = BM25Okapi([tokens(d.page_content) for d in self.chunks])
        self.store = None
        self.client = None
        if dense:
            from langchain_qdrant import QdrantVectorStore
            from qdrant_client import QdrantClient, models
            if embeddings is None:
                from langchain_huggingface import HuggingFaceEmbeddings
                embeddings = HuggingFaceEmbeddings(
                    model_name=os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
                    model_kwargs={"device": "cpu"},
                    encode_kwargs={"normalize_embeddings": True},
                )
            self.client = QdrantClient(":memory:")
            self.client.create_collection("policies", vectors_config=models.VectorParams(
                size=len(embeddings.embed_query("dimension probe")), distance=models.Distance.COSINE))
            self.store = QdrantVectorStore(client=self.client, collection_name="policies", embedding=embeddings)
            self.store.add_documents(self.chunks)

    def search(self, query: str, top_k: int = 4, method: Method = "dense") -> list[dict]:
        if not query.strip() or len(query) > 2000:
            raise ValueError("Use a question between 1 and 2000 characters")
        if not 1 <= top_k <= 10:
            raise ValueError("top_k must be between 1 and 10")
        if method not in ("bm25", "dense", "hybrid"):
            raise ValueError("Unknown retrieval method")
        scores = self.bm25.get_scores(tokens(query))
        sparse = [(self.chunks[i], float(scores[i]))
                  for i in sorted(range(len(scores)), key=lambda i: (-scores[i], i)) if scores[i] > 0]
        if method == "bm25":
            ranked = sparse[:top_k]
        else:
            if self.store is None:
                raise ValueError("Dense index unavailable. Install requirements-dense.txt and restart with --dense")
            dense = self.store.similarity_search_with_score(query, k=min(10, len(self.chunks)))
            if method == "dense":
                ranked = dense[:top_k]
            else:
                # Reciprocal rank fusion: scores from unlike retrievers are not added.
                fused = {}
                for ranking in (dense, sparse[:10]):
                    for rank, (doc, _) in enumerate(ranking, 1):
                        key = doc.metadata["chunk_id"]
                        fused[key] = fused.get(key, 0) + 1 / (60 + rank)
                ranked = [(self.by_id[key], score) for key, score in
                          sorted(fused.items(), key=lambda x: (-x[1], x[0]))[:top_k]]
        return [{"text": doc.page_content, "metadata": doc.metadata, "score": float(score)}
                for doc, score in ranked]

    def metadata(self, policy_id: str):
        if policy_id not in self.policies:
            raise ValueError("No current policy with this ID")
        return self.policies[policy_id]

    def close(self):
        if self.client:
            self.client.close()
