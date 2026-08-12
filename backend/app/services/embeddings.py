"""Local embeddings via fastembed plus small vector-math helpers."""
from __future__ import annotations

from functools import lru_cache
from typing import List

import numpy as np
from fastembed import TextEmbedding

from ..config import get_settings


@lru_cache
def _model() -> TextEmbedding:
    return TextEmbedding(model_name=get_settings().embedding_model)


def embed(texts: List[str]) -> List[np.ndarray]:
    """Return L2-normalized embedding vectors for each input text."""
    if not texts:
        return []
    vecs = list(_model().embed(texts))
    out: List[np.ndarray] = []
    for v in vecs:
        arr = np.asarray(v, dtype=np.float32)
        norm = np.linalg.norm(arr)
        out.append(arr / norm if norm else arr)
    return out


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity for already-normalized vectors (still safe if not)."""
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom else 0.0


def cluster(vectors: List[np.ndarray], threshold: float) -> List[List[int]]:
    """Greedy agglomerative-ish clustering by cosine similarity.

    Returns a list of clusters, each a list of indices into ``vectors``.
    """
    clusters: List[List[int]] = []
    centroids: List[np.ndarray] = []
    for idx, vec in enumerate(vectors):
        placed = False
        for c, centroid in enumerate(centroids):
            if cosine(vec, centroid) >= threshold:
                clusters[c].append(idx)
                members = clusters[c]
                centroids[c] = np.mean([vectors[i] for i in members], axis=0)
                placed = True
                break
        if not placed:
            clusters.append([idx])
            centroids.append(vec)
    return clusters
