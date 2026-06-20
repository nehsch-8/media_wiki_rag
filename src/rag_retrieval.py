# !/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rag_retrieval.py

Local RAG retrieval.
"""

import numpy as np

# own local imports
from src.rag_embedding import LocalEmbedder
from src.local_rag_db_api import RAGSQLiteStore

# ------------------------------------------
# Configuration
# ------------------------------------------
LOCAL_RAG_RETRIEVAL_MODE = "always"
LOCAL_RAG_EMBEDDER = LocalEmbedder()
LOCAL_RAG_DB = RAGSQLiteStore()


# ------------------------------------------
# Retreiver
# ------------------------------------------
class RAGRetriever:
    """
    Retrieval layer connecting:
    - SQLite storage
    - embeddings
    - LocalEmbedder similarity logic
    """

    def __init__(self, db: RAGSQLiteStore, embedder: LocalEmbedder):
        self.db = db
        self.embedder = embedder
        self.embedder.check_model_download(self.embedder.model_name, self.embedder.cache_dir)

        # load all vectors once into memory (Phase 1 design)
        self.embeddings, self.chunk_ids = self.db.load_all_embeddings()

    # ------------------------------------------
    # MAIN RETRIEVAL FUNCTION
    # ------------------------------------------
    def retrieve(self, query: str, top_k: int = 5):
        """
        Step 1: embed query
        Step 2: similarity search
        Step 3: fetch matching chunks
        """

        # 1. embed query
        query_vec = self.embedder.embed_query(query)

        # 2. similarity search (vectorized dot product)
        scores = self.embedder.top_k_similarity(query_vec, self.embeddings, top_k)

        # 3. individual infos
        top_indices = [s[0] for s in scores]
        top_chunk_ids = [self.chunk_ids[i] for i in top_indices]
        top_scores = [float(s[1]) for s in scores]

        # 4. fetch text and metadata from DB
        chunk_rows = self.db.get_chunks_by_ids(top_chunk_ids)

        # 6. Build results
        results = []

        for row, score in zip(chunk_rows, top_scores):
            doc_id = row[1]

            doc = self.db.get_documents_by_ids([doc_id])[0]

            results.append({
                "chunk_id": row[0],
                "doc_id": doc_id,
                "chunk_index": row[2],
                "text": row[3],
                "section": row[5],
                "score": score,

                # 🔥 full MediaWiki provenance
                "title": doc.get("title"),
                "source_url": doc.get("source_url"),
                "file_path": doc.get("file_path"),
                "revision_id": doc.get("revision_id"),
            })

        # 7. Sort by score (safety)
        results.sort(key=lambda x: x["score"], reverse=True)
        return results

# ------------------------------------------
# RUN
# ------------------------------------------
if __name__ == "__main__":
    query = "Wie müssen wir in unseren C-Programmen Enums definieren?"
    retriever = RAGRetriever(LOCAL_RAG_DB, LOCAL_RAG_EMBEDDER)
    retrieved_context = retriever.retrieve(query)