# -*- coding: utf-8 -*-
"""
knowledge_base_update.py

Main skript intended for weekly updates of the local
WikiMedia Knowledge Base for the local RAG pipeline.
"""

import datetime
from pathlib import Path

# own, local imports
from src.wiki_download import download_wiki_pages
from src.wiki_state_db_api import WikiStateRepo
from src.local_rag_db_api import RAGSQLiteStore
from src.config.config_paths import WIKI_PAGES_DIR
from src.text_utilities import chunk_markdown, extract_md_frontmatter
from src.rag_embedding import LocalEmbedder


def full_local_kb_update(source_dir: Path=WIKI_PAGES_DIR, db_rag: RAGSQLiteStore=RAGSQLiteStore()) -> bool:
    # LOG Update start
    print("=" * 60)
    print("STARTING LOCAL KNOWLEDGE BASE UPDATE")
    print(f"Timestamp: {datetime.datetime.now().isoformat()}")
    print("=" * 60)

# INFO: Section commented out because it is already handled by local_prepare_kb_files.py
#    # STEP 1 - Download the Media-Wiki pages
#    # --------------------------------------
#    download_wiki_pages(mode="markdown", pages="custom")

#    # STEP 2 - Clean old stuff from data-base
#    # ---------------------------------------
#    DB_wiki_files_status = WikiStateRepo()
#    DB_wiki_files_status.remove_stale_pages()

    # prepare embedding model
    embedder = LocalEmbedder()

    # load files
    all_md_files = list(source_dir.glob("*.md"))
    print(f"Found {len(all_md_files)} markdown files")
    for md_file in all_md_files:
        # -----------------------------------
        # LOAD MARKDOWN FILE
        # -----------------------------------
        print(f"Loading {md_file.name}...")
        text = md_file.read_text(encoding="utf-8")

        # Extract frontmatter (simple manual parsing)
        metadata, content = extract_md_frontmatter(text)
        title = metadata.get("title", md_file.stem)
        page_id = metadata.get("page_id")
        source_url = metadata.get("source")
        revision_id = metadata.get("revision_id")

        # INSERT Document into RAG DB
        doc_id = db_rag.insert_document(
            title=title,
            source_url=source_url,
            file_path=str(md_file),
            revision_id=revision_id
        )

        # -----------------------------------
        # CHUNKING
        # -----------------------------------
        print(f"Chunking {md_file.name}...")
        chunks = chunk_markdown(content)
        chunk_ids = db_rag.insert_chunks(
            doc_id=doc_id,
            chunks=chunks
        )

        # -----------------------------------
        # EMBEDDING + VECTOR STORAGE
        # -----------------------------------
        print(f"Embedding {len(chunks)} for {md_file.name}...")
        embeddings = embedder.embed_chunks(chunks)
        for chunk_id, embedding in zip(chunk_ids, embeddings):
            db_rag.store_embedding(
                chunk_id=chunk_id,
                embedding=embedding,
                model_name=embedder.get_model_name()
            )

    return True


if __name__ == '__main__':
    # from the knowledge_base_update.py script to download the pages
    # without automatic upload to the Open WebUI.
    full_local_kb_update()