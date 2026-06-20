# -*- coding: utf-8 -*-
"""
llm_local_rag_app.py

Main App to run the local RAG application.

REQUIRES:
---------
- The local knowledgebase needs to be prepared using local_knowledge_base_update.py
- Ollama needs to be installed on the local device e.g. from `curl -fsSL https://ollama.com/install.sh | sh`
"""

import ollama
import time

# own, local imports
from src.llm_local_ollama import OllamaChatClient, download_model_if_needed, LOCAL_LLM_MODEL, rag_system_message, print_ollama_stream, build_rag_prompt
from src.rag_retrieval import RAGRetriever, LOCAL_RAG_DB, LOCAL_RAG_EMBEDDER

# --------------------------------------
# CONFIG
# --------------------------------------

# --------------------------------------
# HELPERS
# --------------------------------------

# --------------------------------------
# APPLICATION
# --------------------------------------
def main():
    # prepare retriever
    retriever = RAGRetriever(
        LOCAL_RAG_DB,
        LOCAL_RAG_EMBEDDER
    )

    # prepare LLM
    llm = OllamaChatClient(LOCAL_LLM_MODEL)

    exit_statements = (
        "quit",
        "exit",
        "q"
    )

    while True:

        print(f"\nEnter {exit_statements} to quit.")
        query = input("Question > ").strip()

        if query.lower() in exit_statements:
            break

        print(f"Starting RAG App... ")
        start = time.time()

        print("\nretrieving...\n")

        # Retrieval
        results = retriever.retrieve(
            query,
            top_k=5
        )

        # Build context
        context = "\n\n".join(
            f"[{i + 1}] {r['title']}\n"
            f"URL: {r['source_url']}\n"
            f"{r['text']}"
            for i, r in enumerate(results)
        )

        sources = "\n".join(
            f"[{i + 1}] {r['source_url']}"
            for i, r in enumerate(results)
        )

        # Build prompt
        rag_prompt = build_rag_prompt(
            query,
            context,
            sources
        )

        print("\ngenerating answer...\n")
        #print(f"started generating after {time.time() - start} seconds")

        # Ask model
        #stream = llm.stream_chat(rag_prompt)

        # Stream answer
        #answer = print_ollama_stream(stream, start)

        # ask model
        answer = llm.regular_chat(rag_prompt)
        #print(f"answer received after {time.time() - start} seconds")
        print("\n--- stats ---")
        print("model:", answer.model)
        print("prompt tokens:", answer.prompt_eval_count)
        print("output tokens:", answer.eval_count)
        print("duration:", answer.total_duration / 1e9, "s")
        answer = answer.message.content
        print("\n--- answer ---")
        print(f"\n{answer}")


        # Add user message
        llm.add_message("user", query)

        # Save answer
        llm.add_message("assistant", answer)


    # check that ollama model is downloaded

    # Initialize the LLM with optimized settings

    # prepare the messages list (including system message for RAG)

    # in endless loop until user quits:
        # let user input a query

        # run query context retrieval

        # add query and context prompt to messages list

        # chat with llm to stream an answer

        # add answer to messages list (if this is not automatically done and is common practice)



if __name__=='__main__':
    main()