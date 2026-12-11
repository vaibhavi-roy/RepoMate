import hashlib
import chromadb
from config.settings import get_settings
from rag.embeddings import embed_texts, embed_query

class VectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=get_settings().chroma_db_path)

    @staticmethod
    def _name(owner: str, repo: str):
        raw = f"{owner}-{repo}".lower()
        safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in raw).strip("-")
        suffix = hashlib.sha1(raw.encode()).hexdigest()[:8]
        return f"repo-{safe[:40]}-{suffix}"

    def collection(self, owner, repo):
        return self.client.get_or_create_collection(
            name=self._name(owner, repo), metadata={"hnsw:space": "cosine"}
        )

    def upsert_chunks(self, owner, repo, chunks):
        if not chunks:
            return 0
        col = self.collection(owner, repo)
        ids = [hashlib.sha1(
            f"{owner}/{repo}:{c.source}:{c.start_line}:{c.text}".encode()
        ).hexdigest() for c in chunks]
        docs = [c.text for c in chunks]
        metadata = [{"owner": owner, "repo": repo, "source": c.source,
                     "start_line": c.start_line, "end_line": c.end_line} for c in chunks]
        col.upsert(ids=ids, documents=docs, metadatas=metadata,
                   embeddings=embed_texts(docs))
        return len(chunks)

    def search(self, owner, repo, query, top_k=5):
        col = self.collection(owner, repo)
        if col.count() == 0:
            return []
        result = col.query(query_embeddings=[embed_query(query)],
                           n_results=max(1, min(top_k, 10)),
                           include=["documents", "metadatas", "distances"])
        return [{"text": doc, "source": meta["source"],
                 "start_line": meta["start_line"], "end_line": meta["end_line"],
                 "distance": distance}
                for doc, meta, distance in zip(
                    result["documents"][0], result["metadatas"][0], result["distances"][0])]

    def search_queries(self, owner, repo, queries, top_k=10):
        matches = []
        seen = set()
        per_query = max(1, min(top_k, 5))
        for focus, query in queries:
            for match in self.search(owner, repo, query, per_query):
                identity = (match["source"], match["start_line"], match["end_line"])
                if identity in seen:
                    continue
                seen.add(identity)
                match["retrieval_focus"] = focus
                matches.append(match)
                if len(matches) >= max(1, min(top_k, 10)):
                    return matches
        return matches

    def count(self, owner, repo):
        return self.collection(owner, repo).count()
