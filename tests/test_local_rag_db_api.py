#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_rag_sqlite_store.py

Unittests for RAGSQLiteStore:
- document insertion
- chunk insertion
- embedding storage
- retrieval correctness (cosine similarity)
"""

import unittest
import os
import numpy as np

from src.local_rag_db_api import RAGSQLiteStore


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestRAGSQLiteStore(unittest.TestCase):
    """Tests for SQLite-based RAG storage and retrieval."""

    def setUp(self):
        """Runs before each test."""
        self.test_db = "test_rag.db"

        # start tests with an empty test DB
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

        self.store = RAGSQLiteStore(self.test_db)

        self.doc_id = None

        self.sample_chunks = [
            "Machine learning is a subset of AI.",
            "Deep learning uses neural networks.",
            "Bananas are yellow fruits."
        ]

        self.embeddings = [
            np.array([1.0, 0.0, 0.0], dtype=np.float32),
            np.array([0.9, 0.1, 0.0], dtype=np.float32),
            np.array([0.0, 0.0, 1.0], dtype=np.float32),
        ]

    def tearDown(self):
        del self.store
        # remove test DB
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    # ---------------------------------------------------------
    # 1. Document insertion
    # ---------------------------------------------------------
    def test_document_insertion(self):

        doc_id = self.store.insert_document(
            title="Test Doc 1",
            source_url="http://example1.com",
            file_path="test1.md",
            revision_id=1
        )
        self.assertEqual(doc_id, 1)

        doc_id = self.store.insert_document(
            title="Test Doc 2",
            source_url="http://example2.com",
            file_path="test2.md",
            revision_id=1
        )
        self.assertEqual(doc_id, 2)

    # ---------------------------------------------------------
    # 2. Chunk insertion
    # ---------------------------------------------------------
    def test_chunk_insertion(self):

        doc_id = self.store.insert_document(
            title="Test Doc",
            source_url="http://example.com",
            file_path="test.md",
            revision_id=1
        )

        test_section = "Test Section"
        chunk_ids = self.store.insert_chunks(doc_id, self.sample_chunks, section=test_section)

        self.assertEqual(chunk_ids, [1, 2, 3])

        conn = self.store._connect()

        rows = conn.execute("""
                    SELECT
                        chunk_id,
                        doc_id,
                        chunk_index,
                        text,
                        char_length,
                        section
                    FROM chunks
                    ORDER BY chunk_id
                """).fetchall()

        conn.close()

        expected = [
            (
                1,
                doc_id,
                0,
                self.sample_chunks[0],
                len(self.sample_chunks[0]),
                test_section
            ),
            (
                2,
                doc_id,
                1,
                self.sample_chunks[1],
                len(self.sample_chunks[1]),
                test_section
            ),
            (
                3,
                doc_id,
                2,
                self.sample_chunks[2],
                len(self.sample_chunks[2]),
                test_section
            )
        ]

        self.assertEqual(rows, expected)

    # ---------------------------------------------------------
    # 4. Embedding storage
    # ---------------------------------------------------------
    def test_store_embedding(self):
        doc_id = self.store.insert_document(
            "Doc", "url", "doc.md", 1
        )

        chunk_id = self.store.insert_chunks(
            doc_id,
            ["chunk"]
        )[0]

        self.store.store_embedding(
            chunk_id,
            self.embeddings[0],
            "test-model"
        )

        conn = self.store._connect()

        row = conn.execute("""
            SELECT
                chunk_id,
                embedding,
                model_name
            FROM embeddings
        """).fetchone()

        conn.close()

        stored_vec = np.frombuffer(
            row[1],
            dtype=np.float32
        )

        self.assertEqual(row[0], 1)
        self.assertEqual(row[2], "test-model")

        np.testing.assert_array_equal(
            stored_vec,
            self.embeddings[0]
        )

    # ---------------------------------------------------------
    # 5. Load embeddings
    # ---------------------------------------------------------
    def test_load_all_embeddings(self):
        doc_id = self.store.insert_document(
            "Doc", "url", "doc.md", 1
        )

        chunk_ids = self.store.insert_chunks(
            doc_id,
            self.sample_chunks
        )

        for cid, emb in zip(
                chunk_ids,
                self.embeddings
        ):
            self.store.store_embedding(
                cid,
                emb,
                "test-model"
            )

        vectors, ids = self.store.load_all_embeddings()

        self.assertEqual(ids, [1, 2, 3])

        expected_vectors = np.vstack(
            self.embeddings
        )

        np.testing.assert_array_equal(
            vectors,
            expected_vectors
        )

    # ---------------------------------------------------------
    # 6. Fetch chunks by IDs
    # ---------------------------------------------------------
    def test_get_chunks_by_ids(self):
        doc_id = self.store.insert_document(
            "Doc", "url", "doc.md", 1
        )

        self.store.insert_chunks(
            doc_id,
            self.sample_chunks,
            section="TEST"
        )

        rows = self.store.get_chunks_by_ids([1, 3])

        expected = [
            (
                1,
                doc_id,
                0,
                self.sample_chunks[0],
                len(self.sample_chunks[0]),
                "TEST"
            ),
            (
                3,
                doc_id,
                2,
                self.sample_chunks[2],
                len(self.sample_chunks[2]),
                "TEST"
            )
        ]

        self.assertEqual(rows, expected)



# ---------------------------------------------------------------------------
# RUN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    unittest.main()