-- Drop existing tables if they already exist.
-- This is useful during development when you want to recreate the schema from scratch.
DROP TABLE IF EXISTS laws;
DROP TABLE IF EXISTS laws_metadata;
DROP TABLE IF EXISTS decrees;
DROP TABLE IF EXISTS laws_metadata_pdf;
DROP TABLE IF EXISTS laws_pdf;
DROP TABLE IF EXISTS pdf_chunks;

-- Stores metadata for each legal document.
-- One row represents one law/decree source page.
CREATE TABLE laws_metadata (
    -- Internal primary key
    id BIGSERIAL PRIMARY KEY,

    -- Official title or name of the legal document
    name TEXT NOT NULL,

    -- Source URL of the document, must be unique
    link TEXT NOT NULL UNIQUE,

    -- Start date of validity
    valid_from DATE,

    -- End date of validity, can be NULL if still in force
    valid_to DATE
);

-- Stores structured content for law-type documents.
-- One row usually represents one scraped paragraph-level unit.
CREATE TABLE laws (
    -- Internal primary key
    id BIGSERIAL PRIMARY KEY,

    -- Reference to the parent document in laws_metadata
    law_metadata_id BIGINT NOT NULL REFERENCES laws_metadata(id) ON DELETE CASCADE,

    -- Chapter number or label, e.g. "I. Fejezet"
    chapter TEXT,

    -- Chapter title
    chapter_title TEXT,

    -- Subheading within the law
    subheading TEXT,

    -- Section number, e.g. "1. §"
    section_number TEXT,

    -- Main textual content of the scraped unit
    content TEXT NOT NULL,

    -- Order of the unit within the document
    order_index INTEGER NOT NULL,

    -- Ensures that one document cannot have two rows with the same order position
    UNIQUE (law_metadata_id, order_index)
);

-- Stores structured content for decree-type documents.
-- One row usually represents one decree point.
CREATE TABLE decrees (
    -- Internal primary key
    id BIGSERIAL PRIMARY KEY,

    -- Reference to the parent document in laws_metadata
    law_metadata_id BIGINT NOT NULL REFERENCES laws_metadata(id) ON DELETE CASCADE,

    -- Subtitle of the decree
    subtitle TEXT,

    -- Point number or label, e.g. "1."
    section_number TEXT,

    -- Main textual content of the scraped decree unit
    content TEXT NOT NULL,

    -- Order of the unit within the document
    order_index INTEGER NOT NULL,

    -- Ensures that one document cannot have two rows with the same order position
    UNIQUE (law_metadata_id, order_index)
);


-- Stores metadata for each pdf documents.
CREATE TABLE laws_metadata_pdf(
    -- Internal primary key
    id BIGSERIAL PRIMARY KEY,

    -- Official title or name of the legal document
    title TEXT NOT NULL,

    -- Source file name or original PDF name
    source_file_name TEXT,

    -- Start date of validity
    valid_from DATE,

    -- End date of validity, can be NULL if still in force
    valid_to DATE
);

-- Stores structured content for law-type pdf documents.
CREATE TABLE laws_pdf (
    -- primary key
    id BIGSERIAL PRIMARY KEY,

    -- Relationship to the document
    document_id BIGINT NOT NULL REFERENCES laws_metadata_pdf(id) ON DELETE CASCADE,

    -- Hierarchy: for example, a paragraph can be the child of a section
    parent_unit_id BIGINT REFERENCES laws_pdf(id) ON DELETE CASCADE,

    -- What type of unit this is
    unit_type TEXT NOT NULL,

    -- For example, "ELSŐ RÉSZ"
    part_number TEXT,

    -- For example, "I. Fejezet"
    chapter_number TEXT,

    -- For example, "ALAPVETŐ RENDELKEZÉSEK"
    chapter_title TEXT,

    -- For example, "Bevezető rendelkezés"
    subheading TEXT,

    -- For example, "1. §"
    section_number TEXT,

    -- For example, "(1)"
    subsection_number TEXT,

    -- For example, "a)"
    point_label TEXT,

    -- Text of this unit
    content TEXT,

    -- Order within the original document
    order_index INTEGER NOT NULL,

    -- Very useful for PDF traceability
    page_number INTEGER,

    UNIQUE (document_id, order_index)
);

-- Chunks for vector search
CREATE TABLE pdf_chunks (
    id BIGSERIAL PRIMARY KEY,

    document_id BIGINT NOT NULL REFERENCES laws_metadata_pdf(id) ON DELETE CASCADE,
    unit_id BIGINT NOT NULL REFERENCES laws_pdf(id) ON DELETE CASCADE,

    -- Chunk text used for search
    chunk_text TEXT NOT NULL,

    -- Chunk order within the document
    chunk_order INTEGER NOT NULL,

    -- Pgvector embedding
    embedding VECTOR(1024),

    chunk_word_count INTEGER,

    UNIQUE (document_id, chunk_order)
);

-- Big chunks for vector search
CREATE TABLE pdf_big_chunks (
    id BIGSERIAL PRIMARY KEY,

    document_id BIGINT NOT NULL REFERENCES laws_metadata_pdf(id) ON DELETE CASCADE,
    unit_id BIGINT NOT NULL REFERENCES laws_pdf(id) ON DELETE CASCADE,

    -- Chunk text used for search
    chunk_text TEXT NOT NULL,

    -- Chunk order within the document
    chunk_order INTEGER NOT NULL,

    -- Pgvector embedding
    embedding VECTOR(1024),

    chunk_word_count INTEGER,

    UNIQUE (document_id, chunk_order)
);