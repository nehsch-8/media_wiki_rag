#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_rag_embedding.py

Unittests for rag_embedding.py
"""

import unittest
import numpy as np
from pathlib import Path
import os

from src.rag_embedding import LocalEmbedder
from src.config.config_project import MODEL_SMALL_MULTILINGUAL


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestLocalEmbedder(unittest.TestCase):
    """Tests for LocalEmbedder API."""

    @classmethod
    def setUpClass(cls):
        """
        Load model once for whole test suite.
        (Loading transformers is expensive.)
        """
        cls.embedder = LocalEmbedder(
            model_name=MODEL_SMALL_MULTILINGUAL
        )

    # ---------------------------------------------------------
    # Model loading
    # ---------------------------------------------------------
    def test_model_loaded(self):

        model_name = self.embedder.get_model_name()
        self.assertEqual(
            model_name,
            MODEL_SMALL_MULTILINGUAL,
            f"Model name {model_name} does not match expectation {MODEL_SMALL_MULTILINGUAL}."
        )

    # ---------------------------------------------------------
    # Embedding dimension
    # ---------------------------------------------------------
    def test_embedding_dimension(self):

        dim = self.embedder.get_embedding_dimension()

        self.assertGreater(dim, 0, f"Embedding dimnsion {dim} is smaller than 0.")

        # e5-small currently = 384. This may need to be updated with future downloads
        self.assertEqual(dim, 384, f"Embedding dimnsion {dim} is not as expected for {MODEL_SMALL_MULTILINGUAL}")

    # ---------------------------------------------------------
    # Single chunk embedding
    # ---------------------------------------------------------
    def test_embed_chunk(self):

        text = "Machine learning is useful."
        vec = self.embedder.embed_chunk(text)

        self.assertIsInstance(
            vec,
            np.ndarray,
            f"Embedding is of wrong datatype."
        )

        self.assertEqual(
            vec.shape,
            (self.embedder.get_embedding_dimension(),),
            f"Actual embedding dimension {vec.shape} does not match the expectation for the model."
        )

        self.assertEqual(
            vec.dtype,
            np.float32,
            f"Unexpected datatype for chunk embedding: {vec.dtype}."
        )

    # ---------------------------------------------------------
    # Query embedding
    # ---------------------------------------------------------
    def test_embed_query(self):

        query = "What is machine learning?"

        vec = self.embedder.embed_query(query)

        self.assertIsInstance(
            vec,
            np.ndarray,
            f"Embedding is of wrong datatype."
        )

        self.assertEqual(
            vec.shape,
            (self.embedder.get_embedding_dimension(),),
            f"Actual embedding dimension {vec.shape} does not match the expectation for the model."
        )

        self.assertEqual(
            vec.dtype,
            np.float32,
            f"Unexpected datatype for query embedding: {vec.dtype}."
        )

    # ---------------------------------------------------------
    # Batch chunk embedding
    # ---------------------------------------------------------
    def test_embed_chunks(self):

        chunks = [
            "Machine learning.",
            "Deep learning.",
            "Neural networks."
        ]

        vectors = self.embedder.embed_chunks(chunks)

        self.assertIsInstance(
            vectors,
            np.ndarray
        )

        self.assertEqual(
            vectors.shape,
            (len(chunks) ,self.embedder.get_embedding_dimension()),
            f"Actual embedding dimension {vectors.shape} does not match the expectation for the model."
        )

    # ---------------------------------------------------------
    # Cosine similarity identical vectors
    # ---------------------------------------------------------
    def test_cosine_similarity_identical(self):
        # Test equal embeddings
        a = np.array(
            [1.0,0.0,0.0],
            dtype=np.float32
        )

        sim = self.embedder.cosine_similarity(
            a,
            a
        )

        self.assertAlmostEqual(
            sim,
            1.0,
            places=5,
            msg=f"The cosine similarity of two equal vectors is {sim} instead of 1."
        )

    # ---------------------------------------------------------
    # Cosine similarity orthogonal vectors
    # ---------------------------------------------------------
    def test_cosine_similarity_orthogonal(self):

        a = np.array(
            [1.0,0.0],
            dtype=np.float32
        )

        b = np.array(
            [0.0,1.0],
            dtype=np.float32
        )

        sim = self.embedder.cosine_similarity(
            a,
            b
        )

        self.assertAlmostEqual(
            sim,
            0.0,
            places=5,
            msg = f"The cosine similarity of two equal vectors is {sim} instead of 0."
        )

    # ---------------------------------------------------------
    # Top-k similarity search
    # ---------------------------------------------------------
    def test_top_k_similarity(self):

        query = np.array(
            [1.0,0.0],
            dtype=np.float32
        )

        embeddings = np.array([
            [1.0,0.0],
            [0.5,0.5],
            [0.0,1.0]
        ], dtype=np.float32)

        result = self.embedder.top_k_similarity(
            query_embedding=query,
            embeddings=embeddings,
            top_k=2
        )

        self.assertEqual(
            len(result),
            2
        )

        self.assertEqual(
            result[0][0],
            0
        )

    # ---------------------------------------------------------
    # Semantic sanity
    # ---------------------------------------------------------
    def test_semantic_similarity(self):

        query = self.embedder.embed_query(
            "What is machine learning?"
        )

        relevant = self.embedder.embed_chunk(
            "Machine learning is a branch of AI."
        )

        unrelated = self.embedder.embed_chunk(
            "Bananas are yellow fruits."
        )

        sim_good = self.embedder.cosine_similarity(
            query,
            relevant
        )

        sim_bad = self.embedder.cosine_similarity(
            query,
            unrelated
        )

        self.assertGreater(
            sim_good,
            sim_bad,
            f"The wrong chunk was selected as similar to the query."
        )

    # ---------------------------------------------------------
    # Model download
    # ---------------------------------------------------------
    def test_model_download(self):
        """
        Ensures model is downloaded only once and cached afterwards.
        """
        if os.getenv("SKIP_HF_MODEL_DOWNLOAD_TESTS") != "0":
            print("\n[INFO] Skipping model download test (set RUN_MODEL_DOWNLOAD_TESTS=1 to enable)")
            self.skipTest("Model download test disabled")

        test_cache_dir = Path("test_model_cache")

        # Clean start (ensure empty cache)
        if test_cache_dir.exists():
            import shutil
            shutil.rmtree(test_cache_dir)

        self.assertFalse(
            test_cache_dir.exists(),
            "Test cache directory should start empty."
        )

        # First call → should download
        first_call = LocalEmbedder.check_model_download(
            model_name=MODEL_SMALL_MULTILINGUAL,
            cache_dir=test_cache_dir
        )

        self.assertTrue(
            first_call,
            "First call should trigger a download."
        )

        self.assertTrue(
            test_cache_dir.exists(),
            "Cache directory should exist after first download."
        )

        # ---------------------------------------------------------
        # Second call → should NOT download
        # ---------------------------------------------------------
        second_call = LocalEmbedder.check_model_download(
            model_name=MODEL_SMALL_MULTILINGUAL,
            cache_dir=test_cache_dir
        )

        self.assertFalse(
            second_call,
            "Second call should use cached model and not download again."
        )

        # ---------------------------------------------------------
        # Cleanup
        # ---------------------------------------------------------
        import shutil
        shutil.rmtree(test_cache_dir, ignore_errors=True)

        self.assertFalse(
            test_cache_dir.exists(),
            "Cache directory should be removed after cleanup."
        )


# ---------------------------------------------------------------------------
# RUN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    unittest.main()