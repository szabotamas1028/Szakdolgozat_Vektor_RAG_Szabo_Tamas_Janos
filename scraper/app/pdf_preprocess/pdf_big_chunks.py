import os
from dataclasses import dataclass, field
from typing import Optional

from db import get_connection
from langchain_ollama import OllamaEmbeddings
from pgvector.psycopg import register_vector


"""
Section-level PDF chunking and embedding pipeline.

This module creates larger chunks from parsed PDF units stored in laws_pdf.

One big chunk corresponds to one section, but if the section is too long,
it is split into multiple big chunks.

Results are stored in pdf_big_chunks.
"""


def count_words(text: str) -> int:
    return len(text.split())


def build_header_text(
    chapter_title: Optional[str],
    subheading: Optional[str],
    section_number: Optional[str],
) -> str:
    parts = []

    if chapter_title:
        parts.append(chapter_title)

    if subheading and subheading != chapter_title:
        parts.append(subheading)

    if section_number:
        parts.append(section_number)

    return "\n".join(parts).strip()


def split_text_by_words(
    text: str,
    max_words: int,
    overlap_words: int = 80,
) -> list[str]:
    words = text.split()

    if not words:
        return []

    if len(words) <= max_words:
        return [text]

    if max_words <= 0:
        raise ValueError("max_words must be greater than 0.")

    if overlap_words < 0:
        raise ValueError("overlap_words must not be negative.")

    if overlap_words >= max_words:
        raise ValueError("overlap_words must be smaller than max_words.")

    chunks = []
    start = 0

    while start < len(words):
        end = min(start + max_words, len(words))
        chunk = " ".join(words[start:end]).strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(words):
            break

        start = end - overlap_words

    return chunks


@dataclass
class SectionBigChunk:
    unit_id: int
    chapter_title: Optional[str]
    subheading: Optional[str]
    section_number: Optional[str]
    parts: list[str] = field(default_factory=list)

    def to_chunk_texts(
        self,
        max_chunk_words: int = 900,
        overlap_words: int = 80,
    ) -> list[str]:
        header_text = build_header_text(
            chapter_title=self.chapter_title,
            subheading=self.subheading,
            section_number=self.section_number,
        )

        header_word_count = count_words(header_text)
        max_body_words = max_chunk_words - header_word_count

        if max_body_words < 100:
            max_body_words = max_chunk_words

        safe_overlap_words = min(overlap_words, max_body_words - 1)

        result_chunks = []
        current_parts = []

        def compose_chunk(parts: list[str]) -> str:
            body_text = "\n".join(
                part.strip() for part in parts if part and part.strip()
            ).strip()

            return "\n".join(
                part for part in [header_text, body_text] if part
            ).strip()

        def flush_current_parts() -> None:
            nonlocal current_parts

            if not current_parts:
                return

            chunk_text = compose_chunk(current_parts)

            if chunk_text:
                result_chunks.append(chunk_text)

            current_parts = []

        for part in self.parts:
            if not part or not part.strip():
                continue

            single_part_chunk = compose_chunk([part])

            if count_words(single_part_chunk) > max_chunk_words:
                flush_current_parts()

                split_parts = split_text_by_words(
                    text=part,
                    max_words=max_body_words,
                    overlap_words=safe_overlap_words,
                )

                for split_part in split_parts:
                    split_chunk_text = compose_chunk([split_part])

                    if split_chunk_text:
                        result_chunks.append(split_chunk_text)

                continue

            candidate_parts = current_parts + [part]
            candidate_chunk = compose_chunk(candidate_parts)

            if current_parts and count_words(candidate_chunk) > max_chunk_words:
                flush_current_parts()
                current_parts = [part]
            else:
                current_parts = candidate_parts

        flush_current_parts()

        return result_chunks


def get_ollama_embeddings() -> OllamaEmbeddings:
    return OllamaEmbeddings(
        model=os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://ollama:11434"),
    )


def format_unit_text(
    unit_type: str,
    section_number: Optional[str],
    subsection_number: Optional[str],
    point_label: Optional[str],
    content: Optional[str],
) -> Optional[str]:
    if not content:
        return None

    label_parts = []

    if unit_type == "section":
        if section_number:
            label_parts.append(section_number)

    elif unit_type == "subsection":
        if subsection_number:
            label_parts.append(subsection_number)

    elif unit_type == "point":
        if subsection_number:
            label_parts.append(subsection_number)
        if point_label:
            label_parts.append(point_label)

    label = " ".join(label_parts).strip()

    if label:
        return f"{label} {content}".strip()

    return content.strip()


def delete_existing_big_chunks_for_document(document_id: int) -> None:
    query = """
        DELETE FROM pdf_big_chunks
        WHERE document_id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (document_id,))
        conn.commit()

    print(f"Korábbi pdf_big_chunks sorok törölve: document_id={document_id}")


def insert_pdf_big_chunk(
    document_id: int,
    unit_id: int,
    chunk_text: str,
    chunk_order: int,
) -> int:
    query = """
        INSERT INTO pdf_big_chunks (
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
            cur.execute(
                query,
                (
                    document_id,
                    unit_id,
                    chunk_text,
                    chunk_order,
                    chunk_word_count,
                ),
            )
            row = cur.fetchone()

        conn.commit()

    if row is None:
        raise RuntimeError("Insert into pdf_big_chunks failed.")

    return row[0]


def update_big_chunk_embedding(chunk_id: int, embedding: list[float]) -> None:
    query = """
        UPDATE pdf_big_chunks
        SET embedding = %s
        WHERE id = %s;
    """

    with get_connection() as conn:
        register_vector(conn)

        with conn.cursor() as cur:
            cur.execute(query, (embedding, chunk_id))

        conn.commit()


def fill_missing_big_embeddings_for_document(
    document_id: int,
    batch_size: int = 16,
) -> None:
    embeddings = get_ollama_embeddings()
    total_updated = 0

    while True:
        select_query = """
            SELECT id, chunk_text
            FROM pdf_big_chunks
            WHERE document_id = %s
              AND embedding IS NULL
            ORDER BY chunk_order
            LIMIT %s;
        """

        with get_connection() as conn:
            register_vector(conn)

            with conn.cursor() as cur:
                cur.execute(select_query, (document_id, batch_size))
                rows = cur.fetchall()

        if not rows:
            print(
                f"Nincs több embedding nélküli big chunk: "
                f"document_id={document_id}, összesen frissítve={total_updated}"
            )
            break

        chunk_ids = [row[0] for row in rows]
        texts = [row[1] for row in rows]

        try:
            vectors = embeddings.embed_documents(texts)
        except Exception as e:
            raise RuntimeError(
                f"Embedding generation failed for pdf_big_chunks, "
                f"document_id={document_id}: {e}"
            ) from e

        if len(chunk_ids) != len(vectors):
            raise RuntimeError(
                f"Chunk count ({len(chunk_ids)}) and embedding count "
                f"({len(vectors)}) do not match."
            )

        for chunk_id, vector in zip(chunk_ids, vectors):
            update_big_chunk_embedding(chunk_id, vector)

        total_updated += len(chunk_ids)

        print(
            f"Big chunk embedding batch kész: document_id={document_id}, "
            f"batch={len(chunk_ids)}, összesen={total_updated}"
        )


def build_section_big_chunks(rows: list[tuple]) -> list[SectionBigChunk]:
    chunks: list[SectionBigChunk] = []
    current_chunk: Optional[SectionBigChunk] = None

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

        formatted_text = format_unit_text(
            unit_type=unit_type,
            section_number=section_number,
            subsection_number=subsection_number,
            point_label=point_label,
            content=content,
        )

        if not formatted_text:
            continue

        if unit_type == "section":
            if current_chunk is not None:
                chunks.append(current_chunk)

            current_chunk = SectionBigChunk(
                unit_id=unit_id,
                chapter_title=chapter_title,
                subheading=subheading,
                section_number=section_number,
            )

            current_chunk.parts.append(formatted_text)
            continue

        if current_chunk is None:
            continue

        current_chunk.parts.append(formatted_text)

    if current_chunk is not None:
        chunks.append(current_chunk)

    return chunks


def process_pdf_big_chunks(
    document_id: int,
    batch_size: int = 16,
    delete_existing: bool = True,
    max_chunk_words: int = 500,
    overlap_words: int = 50,
) -> None:
    if delete_existing:
        delete_existing_big_chunks_for_document(document_id)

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

    section_chunks = build_section_big_chunks(rows)

    inserted_count = 0
    chunk_order = 1

    for section_chunk in section_chunks:
        chunk_texts = section_chunk.to_chunk_texts(
            max_chunk_words=max_chunk_words,
            overlap_words=overlap_words,
        )

        for chunk_text in chunk_texts:
            insert_pdf_big_chunk(
                document_id=document_id,
                unit_id=section_chunk.unit_id,
                chunk_text=chunk_text,
                chunk_order=chunk_order,
            )

            inserted_count += 1
            chunk_order += 1

    fill_missing_big_embeddings_for_document(
        document_id=document_id,
        batch_size=batch_size,
    )

    print(
        f"pdf_big_chunks feltöltve: document_id={document_id}, "
        f"big_chunks={inserted_count}, "
        f"max_chunk_words={max_chunk_words}, "
        f"overlap_words={overlap_words}"
    )