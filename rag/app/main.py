import os

#from retrieval import test_rerank_search, test_search
from chain import ask_rag
from ollama_setup import ensure_ollama_model

"""
This is the main entry point of the RAG application.
"""
def main():
    # Resolve model names from environment with sensible defaults.
    embed_model = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b")
    llm_model = os.getenv("OLLAMA_LLM_MODEL", "qwen3:8b")

    # Ensure required Ollama models are available locally.
    ensure_ollama_model(embed_model)
    ensure_ollama_model(llm_model)

    # Sample question to test the RAG pipeline.
    question = "Ki az adóalany?"
    
    result = ask_rag(question, llm_model=llm_model, k=10, top_n=5)

    print("\n===== KÉRDÉS =====")
    print(question)

    # Print the final answer produced by the LLM.
    print("\n===== VÁLASZ =====")
    print(result["answer"])

    # Show the top retrieved chunks.
    print("\n===== RETRIEVED CHUNKS =====")
    for i, doc in enumerate(result["context"], start=1):
        print(f"\n--- TALÁLAT {i} ---")
        print(doc.page_content)
        print("metadata:", doc.metadata)

if __name__ == "__main__":
    main()