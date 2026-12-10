import os
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
from langchain_community.document_compressors import FlashrankRerank
from retrieval import get_base_retriever
from db import get_connection

"""
This module contains the main application logic for the RAG system, including the function to ask questions using the RAG approach.
"""

# Create the chat model using environment-configured settings.
def get_llm(llm_model: str) -> ChatOllama:
    return ChatOllama(
        model=llm_model,
        base_url=os.getenv("OLLAMA_BASE_URL", "http://ollama:11434"),
        temperature=0,
    )


# System prompt to make strict Hungarian legal answers.
def get_rag_prompt() -> ChatPromptTemplate:
    system_prompt = """
Te egy magyar jogi kérdés-válasz asszisztens vagy.

Feladatod, hogy a felhasználó kérdésére kizárólag a megadott kontextus alapján válaszolj.

Szabályok:
- Csak a kontextusban szereplő információkra támaszkodhatsz.
- Ha a kontextus nem tartalmaz elegendő információt a biztos válaszhoz, ezt egyértelműen mondd ki.
- Ne találj ki jogszabályt, paragrafust, bekezdést, pontot, fogalmat vagy tartalmat.
- Ne használj külső tudást, általános jogi ismeretet vagy feltételezést.
- A válasz legyen pontos, világos, magyar nyelvű, és tartalmazza a kérdés szempontjából releváns lényegi információkat.
- Ha a kontextus több releváns részletet tartalmaz, azokat foglald össze rendezett, jól követhető formában.
- Ha a kérdésre a válasz a kontextus alapján nem dönthető el teljes bizonyossággal, ezt ne rejtsd el, hanem írd le világosan.
- Ne idézz be olyan forrást, amely nem szerepel a megadott kontextusban.
- A válasz végén mindig szerepeljen egy külön "Források:" blokk.
- A "Források:" blokkban kizárólag a kontextusban szereplő "Törvény:" és "Paragrafus:" mezők alapján hivatkozhatsz.
- A forrásokat külön sorokban sorold fel.
- Ne találj ki új hivatkozást, és ne módosítsd a kontextusban szereplő forrásmegnevezéseket.

Válaszformátum:
- Először add meg a tényleges választ.
- A legvégén külön blokkban írd:
Források:
- ...
""".strip()

    # Human prompt injects the user question and retrieved context.
    human_prompt = """
Kérdés:
{question}

Kontextus:
{context}
""".strip()

    return ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", human_prompt),
        ]
    )


# Get law titles and section numbers for all unit IDs present in the retrieved documents.
def get_source_map_for_docs(docs: list[Any]) -> dict[int, tuple[str, str | None]]:
    
    unit_ids = []

    for doc in docs:
        unit_id = doc.metadata.get("unit_id")
        if unit_id is not None:
            unit_ids.append(unit_id)

    if not unit_ids:
        return {}

    # Fetch law titles and section numbers for all unit IDs in one query.
    query = """
    SELECT
        l.id,
        m.title,
        l.section_number
    FROM laws_pdf l
    JOIN laws_metadata_pdf m
      ON m.id = l.document_id
    WHERE l.id = ANY(%s)
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (unit_ids,))
            rows = cur.fetchall()

    source_map: dict[int, tuple[str, str | None]] = {}

    for unit_id, title, section_number in rows:
        source_map[unit_id] = (title, section_number)

    return source_map


# Build a readable context block with explicit source metadata.
# This part is only to make the LLM be able to find the sources properly.
def format_docs(docs: list[Any]) -> str:
    source_map = get_source_map_for_docs(docs)

    parts = []

    for i, doc in enumerate(docs, start=1):
        unit_id = doc.metadata.get("unit_id")
        title, section_number = source_map.get(unit_id, ("Ismeretlen törvény", None))

        block_parts = [f"[Dokumentumrészlet {i}]"]
        block_parts.append(f"Törvény: {title}")

        if section_number:
            block_parts.append(f"Paragrafus: {section_number}")
        else:
            block_parts.append("Paragrafus: Ismeretlen")

        block_parts.append("Szöveg:")
        block_parts.append(doc.page_content)

        parts.append("\n".join(block_parts))

    return "\n\n".join(parts)


# Retrieve, format, prompt, and generate the final answer.
def ask_rag(
    question: str,
    llm_model: str,
    k: int = 10,
    top_n: int = 5,
    table_name: str = "pdf_chunks",
) -> dict:
    base_retriever = get_base_retriever(
        k=k,
        table_name=table_name,
    )

    before_rerank_docs = base_retriever.invoke(question)

    compressor = FlashrankRerank(
        top_n=top_n,
    )

    after_rerank_docs = compressor.compress_documents(
        documents=before_rerank_docs,
        query=question,
    )

    context = format_docs(after_rerank_docs)

    prompt = get_rag_prompt()
    llm = get_llm(llm_model)

    messages = prompt.invoke(
        {
            "question": question,
            "context": context,
        }
    )

    response = llm.invoke(messages)

    return {
        "answer": response.content,

        "context": after_rerank_docs,

        # Debug fields for RAG Triad testing.
        "before_rerank_context": before_rerank_docs,
        "after_rerank_context": after_rerank_docs,
    }