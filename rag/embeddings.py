from functools import lru_cache
from sentence_transformers import SentenceTransformer
from config.settings import get_settings

@lru_cache(maxsize=1)
def model():
    return SentenceTransformer(get_settings().embedding_model)

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors = model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return vectors.tolist()

def embed_query(query: str) -> list[float]:
    return embed_texts([query])[0]
