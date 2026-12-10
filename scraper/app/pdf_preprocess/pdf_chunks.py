
from db import get_connection

import os
from typing import Optional

from langchain_ollama import OllamaEmbeddings
from pgvector.psycopg import register_vector

"""PDF chunking and embedding pipeline.

This module turns parsed PDF units stored in `laws_pdf` into normalized text
chunks and fills missing vector embeddings using an Ollama embedding model.
"""

# Create an embeddings client configured from environment variables.
def get_ollama_embeddings() -> OllamaEmbeddings:
    return OllamaEmbeddings(
        model=os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://ollama:11434"),
    )


# Assemble a normalized chunk text from PDF metadata fields.
def build_chunk_text(
    chapter_title: Optional[str],
    subheading: Optional[str],
    section_number: Optional[str],
    subsection_number: Optional[str],
    point_label: Optional[str],
    content: Optional[str],
) -> Optional[str]:
    if not content:
        return None

    parts = []

    if chapter_title:
        parts.append(chapter_title)

    if subheading:
        if subheading != chapter_title:
            parts.append(subheading)


    ref_parts = []
    if section_number:
        ref_parts.append(section_number)
    if subsection_number:
        ref_parts.append(subsection_number)
    if point_label:
        ref_parts.append(point_label)

    if ref_parts:
        parts.append(" ".join(ref_parts))

    parts.append(content)

    chunk_text = "\n".join(parts).strip()
    return chunk_text if chunk_text else None


def count_words(text: str) -> int:
    return len(text.split())

# Insert a single chunk row without embedding and return its id.
def insert_pdf_chunk(
    document_id: int,
    unit_id: int,
    chunk_text: str,
    chunk_order: int,
) -> int:
    query = """
    INSERT INTO pdf_chunks (
        document_id,
        unit_id,
        chunk_text,
        chunk_order,
        embedding,
        chunk_word_count
    )
    VALUES (%s, %s, %s, %s, NULL, %s)
    RETURNING id;
    """

    chunk_word_count = count_words(chunk_text)

    with get_connection() as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(query, (document_id, unit_id, chunk_text, chunk_order, chunk_word_count))
            row = cur.fetchone()
            if row is None:
                raise RuntimeError("Insert into pdf_chunks failed.")
            return row[0]


# Store the generated embedding vector for an existing chunk.
def update_chunk_embedding(chunk_id: int, embedding: list[float]) -> None:
    query = """
    UPDATE pdf_chunks
    SET embedding = %s
    WHERE id = %s;
    """

    with get_connection() as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(query, (embedding, chunk_id))
        conn.commit()


# Batch-generate and store missing embeddings for a document.
def fill_missing_embeddings_for_document(document_id: int, batch_size: int = 32) -> None:
    embeddings = get_ollama_embeddings()
    total_updated = 0

    while True:
        query = """
        SELECT id, chunk_text
        FROM pdf_chunks
        WHERE document_id = %s
          AND embedding IS NULL
        ORDER BY chunk_order
        LIMIT %s;
        """

        with get_connection() as conn:
            register_vector(conn)
            with conn.cursor() as cur:
                cur.execute(query, (document_id, batch_size))
                rows = cur.fetchall()

        if not rows:
            print(
                f"Nincs több embedding nélküli chunk ehhez a dokumentumhoz: "
                f"document_id={document_id}, összesen frissítve={total_updated}"
            )
            break

        chunk_ids = [row[0] for row in rows]
        texts = [row[1] for row in rows]

        try:
            vectors = embeddings.embed_documents(texts)
        except Exception as e:
            raise RuntimeError(f"Embedding generation failed for document_id={document_id}: {e}") from e

        if len(chunk_ids) != len(vectors):
            raise RuntimeError(
                f"Chunk count ({len(chunk_ids)}) and embedding count ({len(vectors)}) do not match."
            )

        for chunk_id, vector in zip(chunk_ids, vectors):
            update_chunk_embedding(chunk_id, vector)

        total_updated += len(chunk_ids)
        print(
            f"Embedding batch kész: document_id={document_id}, "
            f"batch={len(chunk_ids)}, összesen={total_updated}"
        )


# Build chunks from parsed PDF units and ensure embeddings are filled.
def process_pdf_chunks(document_id: int) -> None:
    query = """
    SELECT
        id,
        unit_type,
        chapter_title,
        subheading,
        section_number,
        subsection_number,
        point_label,
        content
    FROM laws_pdf
    WHERE document_id = %s
    ORDER BY order_index;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (document_id,))
            rows = cur.fetchall()

    chunk_order = 1

    for row in rows:
        (
            unit_id,
            unit_type,
            chapter_title,
            subheading,
            section_number,
            subsection_number,
            point_label,
            content,
        ) = row

        if unit_type not in {"section", "subsection", "point"}:
            continue

        chunk_text = build_chunk_text(
            chapter_title=chapter_title,
            subheading=subheading,
            section_number=section_number,
            subsection_number=subsection_number,
            point_label=point_label,
            content=content,
        )

        if not chunk_text:
            continue

        insert_pdf_chunk(
            document_id=document_id,
            unit_id=unit_id,
            chunk_text=chunk_text,
            chunk_order=chunk_order,
        )
        chunk_order += 1

    fill_missing_embeddings_for_document(document_id=document_id)
    
    print(f"pdf_chunks feltöltve: document_id={document_id}, chunks={chunk_order - 1}")