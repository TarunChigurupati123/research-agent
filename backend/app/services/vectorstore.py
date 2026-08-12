"""Qdrant-backed store for embedded evidence chunks.

The collection is used to (a) persist retrieved source material so it can be
re-queried across iterations, and (b) support semantic dedup / recall.
"""
from __future__ import annotations

import uuid
from functools import lru_cache
from typing import List, Optional

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from ..config import get_settings
from .embeddings import embed


@lru_cache
def _client() -> QdrantClient:
    settings = get_settings()
    # Embedded local mode: runs inside this process against a folder on disk.
    # No Docker or server required. This is the default.
    if settings.qdrant_path:
        return QdrantClient(path=settings.qdrant_path)
    # Remote/server mode (optional): set QDRANT_URL to use it.
    if settings.qdrant_url:
        return QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
        )
    # Last resort: in-memory (data is lost when the process stops).
    return QdrantClient(location=":memory:")


def ensure_collection() -> None:
    settings = get_settings()
    client = _client()
    if not client.collection_exists(settings.qdrant_collection):
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=VectorParams(
                size=settings.embedding_dim, distance=Distance.COSINE
            ),
        )


def upsert_chunks(chunks: List[dict]) -> None:
    """Persist chunks. Each chunk: {text, url, title, domain, sub_question_id}."""
    if not chunks:
        return
    settings = get_settings()
    ensure_collection()
    vectors = embed([c["text"] for c in chunks])
    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vec.tolist(),
            payload=chunk,
        )
        for chunk, vec in zip(chunks, vectors)
    ]
    _client().upsert(collection_name=settings.qdrant_collection, points=points)


def search(query: str, limit: int = 8) -> List[dict]:
    settings = get_settings()
    ensure_collection()
    qvec = embed([query])
    if not qvec:
        return []
    hits = _client().search(
        collection_name=settings.qdrant_collection,
        query_vector=qvec[0].tolist(),
        limit=limit,
    )
    return [{"score": h.score, **(h.payload or {})} for h in hits]
