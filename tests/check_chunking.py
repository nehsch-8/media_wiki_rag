from src.local_rag_db_api import RAGSQLiteStore

def check_chunks():
    db = RAGSQLiteStore()

    vecs, chunk_ids = db.load_all_embeddings()
    chunks = db.get_chunks_by_ids(chunk_ids)
    for chunk in chunks:
        print(f"\n{chunk}\n")


if __name__=='__main__':
 check_chunks()