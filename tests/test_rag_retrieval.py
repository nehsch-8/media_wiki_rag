# !/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_rag_retrieval.py

Test for the local retrieval.
"""

import unittest
import os
import shutil

# own, local imports
from src.rag_retrieval import RAGRetriever
from src.rag_embedding import LocalEmbedder
from src.local_rag_db_api import RAGSQLiteStore
from src.config.config_project import MODEL_SMALL_MULTILINGUAL


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestRagRetrieval(unittest.TestCase):
    """Tests for LocalEmbedder API."""

    @classmethod
    def setUpClass(cls):
        """
        Load retreiver once to use during all tests.
        """
        # prepare test RAG DB
        cls.db_path = "test_rag.db"
        if os.path.exists(cls.db_path):
            os.remove(cls.db_path)
        cls.db = RAGSQLiteStore(
            db_path = cls.db_path
        )

        # prepare test embedder
        cls.embedder = LocalEmbedder(
            model_name=MODEL_SMALL_MULTILINGUAL
        )

        # prepare embedded knowledgebase
        doc_id = cls.db.insert_document(
            title="Test Salary Doc",
            source_url="http://example.com/test-salary",
            file_path="test_salary.md",
            revision_id=1,
        )
        chunks = ["First about salary: Tho older you get, the more it raises.",
                  "Second: we have a coding guideline - especially for C-Code",
                  "Lastly: machine learning is useful."]
        cls.chunk_ids = cls.db.insert_chunks(
            doc_id=doc_id,
            chunks=chunks
        )
        cls.embeddings = cls.embedder.embed_chunks(chunks)
        for chunk_id, embedding in zip(cls.chunk_ids, cls.embeddings):
            cls.db.store_embedding(
                chunk_id=chunk_id,
                embedding=embedding,
                model_name=cls.embedder.get_model_name()
            )

        # load retriever
        cls.retriever = RAGRetriever(
            db = cls.db,
            embedder = cls.embedder,
        )

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(cls.db_path):
            os.remove(cls.db_path)

    # ---------------------------------------------------------
    # Test Init
    # ---------------------------------------------------------
    def test_init_retriever(self):
        self.assertEqual(self.retriever.chunk_ids,
                         self.chunk_ids,
                         f"The chunk IDs loaded by the retriever {self.retriever.chunk_ids} don't match the input {self.chunk_ids}."
                         )
        self.assertEqual(self.retriever.embeddings.all(),
                         self.embeddings.all(),
                         f"The embeddings loaded by the retriever {self.retriever.embeddings} don't match the input {self.embeddings}."
                         )

    # ---------------------------------------------------------
    # Test Retrieval for unknown subject
    # ---------------------------------------------------------
    def test_retrieve_available_subject(self):
        query = "What information do we have about salary and age?"
        top_k = 2
        result = self.retriever.retrieve(query, top_k=top_k)
        scores = [r['score'] for r in result]

        self.assertGreater(max(scores),
                           0.8,
                           msg="Too low scores for a subject which is available in the context knowledge-base.")

    # ---------------------------------------------------------
    # Test Retrieval for unknown subject
    # ---------------------------------------------------------
    def test_retrieve_missing_subject(self):
        query = "What information do we have about Bob and Alice?"
        top_k = 2
        result = self.retriever.retrieve(query, top_k=top_k)
        scores = [r['score'] for r in result]

        for score in scores:
            self.assertLess(score,
                            0.8,
                            msg="Too high scores for a subject which is not in the context knowledge-base.")


# ---------------------------------------------------------------------------
# RUN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    unittest.main()