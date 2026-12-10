import os

from db import get_connection
from chain import ask_rag
from ollama_setup import ensure_ollama_model
from tokenizer_service import tokenize_text
from model_config import (
    get_current_llm_model,
    get_current_tokenizer_model,
)

def print_docs_for_debug(
    title: str,
    docs: list,
    max_chars_per_chunk: int = 2500,
) -> None:
    print("\n" + "=" * 120)
    print(title)
    print("=" * 120)

    for i, doc in enumerate(docs, start=1):
        print(f"\n--- CHUNK {i} ---")
        print("metadata:", doc.metadata)

        text = doc.page_content or ""

        if len(text) > max_chars_per_chunk:
            text = text[:max_chars_per_chunk] + "\n..."

        print(text)

# Run the RAG chain and print diagnostics to the console.
def answer_question(
    question: str,
    debug: bool = False,
) -> dict:
    embed_model = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b")
    llm_model = get_current_llm_model()

    chunk_table = "pdf_big_chunks"

    ensure_ollama_model(embed_model)
    ensure_ollama_model(llm_model)

    result = ask_rag(
        question,
        llm_model=llm_model,
        k=10,
        top_n=5,
        table_name=chunk_table,
    )

    print("\n" + "=" * 120)
    print("\n===== RAG KÉRDÉS =====")
    print("=" * 120)
    print(question)

    print("\n===== RAG VÁLASZ =====")
    print(result["answer"])

    if debug:
        print_docs_for_debug(
            title="RERANKING ELŐTTI KONTEXTUS",
            docs=result["before_rerank_context"],
        )

        print_docs_for_debug(
            title="RERANKING UTÁNI KONTEXTUS",
            docs=result["after_rerank_context"],
        )

    return {
        "answer": result["answer"],
    }

# Read document metadata from Postgres database to display available documents in the UI.
def get_available_documents() -> list[dict]:
    query = """
    SELECT
        id,
        title,
        source_file_name,
        valid_from,
        valid_to
    FROM laws_metadata_pdf
    ORDER BY id;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()

    documents = []
    for row in rows:
        doc_id, title, source_file_name, valid_from, valid_to = row
        documents.append(
            {
                "id": doc_id,
                "title": title,
                "source_file_name": source_file_name,
                "valid_from": str(valid_from) if valid_from else None,
                "valid_to": str(valid_to) if valid_to else None,
            }
        )

    return documents


# Use the active tokenizer model selected in the shared config.
def tokenize_input(text: str) -> dict:
    tokenizer_model = get_current_tokenizer_model()
    return tokenize_text(text, tokenizer_model)