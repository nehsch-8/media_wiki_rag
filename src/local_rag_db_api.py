# !/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
local_rag_db_api.py
"""

# ------------------------------------------
# RAG SQLITE STORAGE + RETRIEVAL LAYER
# ------------------------------------------
#
# Pipeline:
# Markdown files
#   → chunking
#   → embedding
#   → SQLite storage
#   → brute-force cosine retrieval
#
# No FAISS (Phase 1 system)
# ------------------------------------------

import sqlite3
import numpy as np
from typing import List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

# own, local imports
from src.config.config_paths import DATA_DIR


# ------------------------------------------
# CONFIG
# ------------------------------------------

DB_PATH = DATA_DIR / "rag_local.db"


# ------------------------------------------
# DATA MODEL
# ------------------------------------------

@dataclass
class Chunk:
    chunk_id: int
    doc_id: int
    chunk_index: int
    text: str
    embedding: np.ndarray


# ------------------------------------------
# DATABASE LAYER
# ------------------------------------------

class RAGSQLiteStore:
    """
    SQLite-based RAG storage system.

    Stores:
    - documents (markdown pages)
    - chunks (retrieval units)
    - embeddings (vector representations)

    Retrieval:
    - brute-force cosine similarity
    """

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()

    # --------------------------------------
    # CONNECTION
    # --------------------------------------

    def _connect(self):
        return sqlite3.connect(self.db_path)

    # --------------------------------------
    # INIT SCHEMA
    # --------------------------------------

    def _init_db(self):
        conn = self._connect()
        cursor = conn.cursor()

        # documents table (page-level metadata)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            source_url TEXT,
            file_path TEXT,
            revision_id INTEGER,
            created_at TEXT
        )
        """)

        # chunks table (text only)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            chunk_id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id INTEGER,
            chunk_index INTEGER,
            text TEXT,
            char_length INTEGER,
            section TEXT
        )
        """)

        # embeddings table (vector storage)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS embeddings (
            chunk_id INTEGER PRIMARY KEY,
            embedding BLOB,
            model_name TEXT,
            created_at TEXT
        )
        """)

        conn.commit()
        conn.close()

    # --------------------------------------
    # DOCUMENT INSERTION
    # --------------------------------------

    def insert_document(
        self,
        title: str,
        source_url: str,
        file_path: str,
        revision_id: int
    ) -> int:

        conn = self._connect()
        cursor = conn.cursor()

        # Check if document already exists
        cursor.execute("""
                SELECT doc_id, revision_id
                FROM documents
                WHERE source_url = ?
            """, (source_url,))
        row = cursor.fetchone()
        if row:
            doc_id = row[0]
            # Optional: update metadata
            cursor.execute("""
                    UPDATE documents
                    SET title = ?,
                        file_path = ?,
                        revision_id = ?
                    WHERE doc_id = ?
                """, (
                title,
                file_path,
                revision_id,
                doc_id
            ))
            conn.commit()
            conn.close()
            return doc_id

        # inserting new document
        cursor.execute("""
        INSERT INTO documents
        (title, source_url, file_path, revision_id, created_at)
        VALUES (?, ?, ?, ?, ?)
        """, (
            title,
            source_url,
            file_path,
            revision_id,
            datetime.utcnow().isoformat()
        ))

        conn.commit()
        doc_id = cursor.lastrowid
        conn.close()

        return doc_id

    # --------------------------------------
    # CHUNK INSERTION
    # --------------------------------------

    def insert_chunks(
        self,
        doc_id: int,
        chunks: List[str],
        section: Optional[str] = None
    ) -> List[int]:

        conn = self._connect()
        cursor = conn.cursor()

        chunk_ids = []

        for i, chunk_text in enumerate(chunks):

            cursor.execute("""
            INSERT INTO chunks
            (doc_id, chunk_index, text, char_length, section)
            VALUES (?, ?, ?, ?, ?)
            """, (
                doc_id,
                i,
                chunk_text,
                len(chunk_text),
                section
            ))

            chunk_ids.append(cursor.lastrowid)

        conn.commit()
        conn.close()

        return chunk_ids

    # --------------------------------------
    # EMBEDDING STORAGE
    # --------------------------------------

    def store_embedding(
        self,
        chunk_id: int,
        embedding: np.ndarray,
        model_name: str
    ):

        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT OR REPLACE INTO embeddings
        (chunk_id, embedding, model_name, created_at)
        VALUES (?, ?, ?, ?)
        """, (
            chunk_id,
            embedding.astype(np.float32).tobytes(),
            model_name,
            datetime.utcnow().isoformat()
        ))

        conn.commit()
        conn.close()

    # --------------------------------------
    # LOAD ALL EMBEDDINGS (FOR RETRIEVAL)
    # --------------------------------------

    def load_all_embeddings(self) -> Tuple[np.ndarray, List[int]]:

        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT chunk_id, embedding FROM embeddings
        """)

        rows = cursor.fetchall()
        conn.close()

        chunk_ids = []
        vectors = []

        for chunk_id, blob in rows:
            vec = np.frombuffer(blob, dtype=np.float32)
            chunk_ids.append(chunk_id)
            vectors.append(vec)

        return np.vstack(vectors), chunk_ids

    # --------------------------------------
    # FETCH CHUNKS
    # --------------------------------------

    def get_chunks_by_ids(self, chunk_ids: List[int]):

        conn = self._connect()
        cursor = conn.cursor()

        placeholders = ",".join("?" for _ in chunk_ids)

        cursor.execute(f"""
        SELECT chunk_id, doc_id, chunk_index, text, char_length, section
        FROM chunks
        WHERE chunk_id IN ({placeholders})
        """, chunk_ids)

        rows = cursor.fetchall()
        conn.close()

        return rows

    def get_documents_by_ids(self, doc_ids: List[int]):
        conn = self._connect()
        cursor = conn.cursor()

        placeholders = ",".join("?" for _ in doc_ids)

        cursor.execute(f"""
            SELECT doc_id, title, source_url, file_path, revision_id
            FROM documents
            WHERE doc_id IN ({placeholders})
        """, doc_ids)

        rows = cursor.fetchall()
        conn.close()

        return [
            {
                "doc_id": row[0],
                "title": row[1],
                "source_url": row[2],
                "file_path": row[3],
                "revision_id": row[4],
            }
            for row in rows
        ]