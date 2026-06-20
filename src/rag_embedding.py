#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rag_embedding.py

Embedding layer for local multilingual RAG.

Source: The model is used according to the description on:
https://huggingface.co/intfloat/multilingual-e5-small
(That's why we added "passage" and "query" to the strings)

Features:
- local model download / loading
- chunk embeddings
- query embeddings
- cosine similarity
- batch embedding
- embedding dimension inspection
"""

import numpy as np
from pathlib import Path
from typing import List

from sentence_transformers import SentenceTransformer
from huggingface_hub import snapshot_download, scan_cache_dir

# own, local imports
from src.config.config_paths import MODEL_DIR
from src.config.config_project import RETRIEVAL_DEFAULT_MODEL

# ------------------------------------------
# EMBEDDING LAYER
# ------------------------------------------
class LocalEmbedder:
    """
    Local embedding interface for multilingual RAG.

    Supports:
    - model download
    - local model loading
    - chunk embeddings
    - query embeddings
    - cosine similarity
    - batch embedding
    """

    def __init__(self, model_name: str = RETRIEVAL_DEFAULT_MODEL, cache_dir: Path = MODEL_DIR):

        self.model_name = model_name
        self.cache_dir = cache_dir

        self.model = SentenceTransformer(
            model_name,
            cache_folder=str(cache_dir),
            local_files_only=True
        )

    # --------------------------------------
    # MODEL INFO
    # --------------------------------------
    def get_model_name(self) -> str:
        """Return currently loaded model name."""
        return self.model_name

    def get_embedding_dimension(self) -> int:
        """Return output embedding dimension."""
        return self.model.get_sentence_embedding_dimension()

    # --------------------------------------
    # EMBEDDING
    # --------------------------------------
    def embed_chunk(self, text: str) -> np.ndarray:
        """
        Embed one document chunk.
        Uses E5 passage prefix.
        """

        return self.model.encode(
            f"passage: {text}",
            convert_to_numpy=True,
            normalize_embeddings=True
        )

    def embed_query(
        self,
        query: str
    ) -> np.ndarray:
        """
        Embed one search query.
        Uses E5 query prefix.
        """

        return self.model.encode(
            f"query: {query}",
            convert_to_numpy=True,
            normalize_embeddings=True
        )

    def embed_chunks(self, chunks: List[str]) -> np.ndarray:
        """
        Embed multiple chunks at once.

        Faster than repeated single calls.
        """

        passages = [
            f"passage: {chunk}"
            for chunk in chunks
        ]

        return self.model.encode(
            passages,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

    # --------------------------------------
    # COSINE SIMILARITY
    # --------------------------------------
    @staticmethod
    def cosine_similarity(
        a: np.ndarray,
        b: np.ndarray
    ) -> float:
        """
        Compute cosine similarity.
        """

        return float(
            np.dot(a, b) /
            (np.linalg.norm(a) * np.linalg.norm(b))
        )

    # --------------------------------------
    # TOP-K SIMILARITY SEARCH
    # --------------------------------------
    @staticmethod
    def top_k_similarity(
        query_embedding: np.ndarray,
        embeddings: np.ndarray,
        top_k: int = 5
    ):
        """
        Brute-force similarity ranking.

        Useful before FAISS.
        """

        similarities = embeddings @ query_embedding

        ranked_indices = np.argsort(
            similarities
        )[::-1]

        ranked_indices = ranked_indices[:top_k]

        return [
            (
                int(idx),
                float(similarities[idx])
            )
            for idx in ranked_indices
        ]

    # --------------------------------------
    # MODEL DOWNLOAD CHECK
    # --------------------------------------
    @staticmethod
    def check_model_download(model_name: str, cache_dir: Path) -> bool:
        """
        Returns:
            True  -> model was downloaded now
            False -> already existed locally
        """

        cache_dir = Path(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)

        # Inspect HF cache
        cache_info = scan_cache_dir(cache_dir)

        already_cached = any(
            model_name in repo.repo_id
            for repo in cache_info.repos
        )

        if already_cached:
            return False # No download

        # Download if missing
        snapshot_download(
            repo_id=model_name,
            cache_dir=str(cache_dir),
            local_files_only=False
        )

        return True # Download