"""Local embedding service using sentence-transformers with caching, offline fallback, and cosine similarity."""

import hashlib
import os
import re
from typing import List, Optional, Tuple, Union
import numpy as np
from backend.app.core.config import settings
from backend.app.core.logging import logger

_model_instance = None


def get_embedding_model():
    """Lazy loader for local SentenceTransformer model with offline and test fallback."""
    global _model_instance
    if _model_instance is not None:
        return _model_instance

    # Fast offline / test mode fallback to prevent slow network downloads in CI/tests
    if os.environ.get("TESTING") == "1" or settings.EMBEDDING_MODEL.lower() in ["mock", "fallback", "offline"]:
        logger.info("Using deterministic offline embedding provider.")
        _model_instance = "fallback"
        return _model_instance

    try:
        from sentence_transformers import SentenceTransformer
        logger.info(f"Loading local embedding model: {settings.EMBEDDING_MODEL}")
        _model_instance = SentenceTransformer(settings.EMBEDDING_MODEL)
    except Exception as exc:
        logger.warning(
            f"SentenceTransformer model could not be loaded ({exc}). Using deterministic fallback."
        )
        _model_instance = "fallback"

    return _model_instance


def compute_fallback_embedding(text: str, dim: int = 384) -> np.ndarray:
    """Generates a deterministic vector representation for offline/test environments.
    
    Combines token hashing and character 3-grams to ensure exact tokens produce 1.0 similarity
    and sub-strings / related phrases produce partial similarity.
    """
    vec = np.zeros(dim, dtype=np.float32)
    cleaned = re.sub(r"[^\w\s]", " ", text.lower()).strip()
    words = cleaned.split()
    if not words:
        return vec

    # 1. Whole word hashing
    for i, word in enumerate(words):
        # 3 hashes per word for spread
        for salt in [0, 13, 29]:
            h = int(hashlib.md5(f"{word}_{salt}".encode("utf-8")).hexdigest(), 16)
            idx = h % dim
            sign = 1.0 if (h % 2 == 0) else -1.0
            vec[idx] += sign * (2.0 / (i + 1) ** 0.3)

    # 2. Character tri-grams for morphological similarity
    for word in words:
        padded = f"^{word}$"
        for j in range(len(padded) - 2):
            trigram = padded[j : j + 3]
            h = int(hashlib.md5(trigram.encode("utf-8")).hexdigest(), 16)
            idx = h % dim
            sign = 1.0 if (h % 2 == 0) else -1.0
            vec[idx] += sign * 0.5

    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec


def encode_texts(texts: List[str]) -> np.ndarray:
    """Encodes a list of text strings into normalized embedding vectors."""
    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    model = get_embedding_model()
    if model != "fallback":
        try:
            embeddings = model.encode(texts, normalize_embeddings=True)
            return np.array(embeddings, dtype=np.float32)
        except Exception as e:
            logger.warning(f"Embedding encoding failed, falling back to deterministic: {e}")

    vectors = [compute_fallback_embedding(t) for t in texts]
    return np.array(vectors, dtype=np.float32)


def cosine_similarity_score(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """Computes cosine similarity between two 1D vectors, returning value in [0.0, 1.0]."""
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    dot = float(np.dot(vec1, vec2))
    sim = dot / (norm1 * norm2)
    # Clamp to [0.0, 1.0]
    return max(0.0, min(1.0, round(float(sim), 4)))


def compute_semantic_match(query: str, candidates: List[str]) -> Tuple[float, Optional[str]]:
    """Finds the candidate string with highest cosine similarity to query.
    
    Returns:
        (max_similarity, best_matching_candidate_string)
    """
    if not candidates or not query:
        return 0.0, None

    all_texts = [query] + candidates
    embeddings = encode_texts(all_texts)

    query_vec = embeddings[0]
    candidate_vecs = embeddings[1:]

    dots = np.dot(candidate_vecs, query_vec)
    best_idx = int(np.argmax(dots))
    best_score = float(dots[best_idx])
    best_score_clamped = max(0.0, min(1.0, round(best_score, 4)))

    return best_score_clamped, candidates[best_idx]
