# This module parses Hungarian law PDFs and loads structured content into the database.
# It extracts metadata (title, validity), walks pages line by line, and builds a
# hierarchy of parts/chapters/sections/subsections/points with ordering and page refs.
# It also filters noise, trims footnotes, normalizes whitespace, and prepares chunk data for embedding.
# Use process_pdf() to run the full pipeline for a single PDF.

from db import get_connection
from pdf_preprocess.pdf_chunks import process_pdf_chunks
from pdf_preprocess.pdf_big_chunks import process_pdf_big_chunks

import re
from pathlib import Path
from typing import Optional

import pdfplumber


PART_RE = re.compile(r"^[A-ZÁÉÍÓÖŐÚÜŰ]+\s+RÉSZ$")
CHAPTER_RE = re.compile(r"^[IVXLCDM]+\.\s*Fejezet$")
SECTION_RE = re.compile(r"^(\d+(?:/[A-Z]|[A-Z])?\.\s§)\s*(.*)$")
SUBSECTION_RE = re.compile(r"^(\(\d+[a-z]?\))\s*(.*)$")
POINT_RE = re.compile(r"^([a-z]{1,2}\))\s*(.*)$")


def extract_first_page_text(pdf_path: Path) -> str:
    with pdfplumber.open(pdf_path) as pdf:
        if not pdf.pages:
            raise ValueError(f"No pages found in PDF: {pdf_path}")
        return pdf.pages[0].extract_text() or ""


def extract_all_pages(pdf_path: Path) -> list[tuple[int, str]]:
    with pdfplumber.open(pdf_path) as pdf:
        if not pdf.pages:
            raise ValueError(f"No pages found in PDF: {pdf_path}")
        return [(idx, page.extract_text() or "") for idx, page in enumerate(pdf.pages, start=1)]


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_hungarian_date(date_str: str) -> str:
    """
    Example:
    '2026. 01. 01.' -> '2026-01-01'
    """
    cleaned = re.sub(r"\s+", "", date_str).strip(".")
    year, month, day = cleaned.split(".")
    return f"{year}-{month}-{day}"


def extract_title(lines: list[str]) -> str:
    law_id_pattern = re.compile(r"^\d{4}\.\s*évi\s+[A-Z0-9/]+\.\s*törvény$", re.IGNORECASE)

    for i in range(len(lines) - 1):
        first = lines[i]
        second = lines[i + 1]

        if law_id_pattern.match(first):
            if (
                "Hatályos:" not in second
                and "Lekérdezés ideje:" not in second
                and not re.match(r"^\-\s*\d+\s*\-$", second)
                and not second.startswith("http")
                and not re.match(r"^\d{4}\.\s*\d{2}\.\s*\d{2}\.", second)
            ):
                return normalize_whitespace(f"{first} {second}")

    raise ValueError("Could not extract legal document title from first page.")


def extract_title_and_validity(first_page_text: str) -> tuple[str, Optional[str], Optional[str]]:
    lines = [normalize_whitespace(line) for line in first_page_text.splitlines() if line.strip()]

    title = extract_title(lines)

    validity_pattern = re.compile(
        r"Hatályos:\s*(\d{4}\.\s*\d{2}\.\s*\d{2}\.)\s*[–-]\s*(\d{4}\.\s*\d{2}\.\s*\d{2}\.)"
    )

    valid_from = None
    valid_to = None

    for line in lines[:20]:
        match = validity_pattern.search(line)
        if match:
            valid_from = parse_hungarian_date(match.group(1))
            valid_to = parse_hungarian_date(match.group(2))
            break

    return title, valid_from, valid_to


def insert_law_metadata(
    title: str,
    source_file_name: str,
    valid_from: Optional[str],
    valid_to: Optional[str],
) -> int:
    query = """
    INSERT INTO laws_metadata_pdf (title, source_file_name, valid_from, valid_to)
    VALUES (%s, %s, %s, %s)
    RETURNING id;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (title, source_file_name, valid_from, valid_to))
            row = cur.fetchone()
            if row is None:
                raise RuntimeError("Insert failed: no id returned.")
            return row[0]


def insert_laws_pdf_unit(
    document_id: int,
    parent_unit_id: Optional[int],
    unit_type: str,
    part_number: Optional[str],
    chapter_number: Optional[str],
    chapter_title: Optional[str],
    subheading: Optional[str],
    section_number: Optional[str],
    subsection_number: Optional[str],
    point_label: Optional[str],
    content: Optional[str],
    order_index: int,
    page_number: Optional[int],
) -> int:
    query = """
    INSERT INTO laws_pdf (
        document_id,
        parent_unit_id,
        unit_type,
        part_number,
        chapter_number,
        chapter_title,
        subheading,
        section_number,
        subsection_number,
        point_label,
        content,
        order_index,
        page_number
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING id;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    document_id,
                    parent_unit_id,
                    unit_type,
                    part_number,
                    chapter_number,
                    chapter_title,
                    subheading,
                    section_number,
                    subsection_number,
                    point_label,
                    content,
                    order_index,
                    page_number,
                ),
            )
            row = cur.fetchone()
            if row is None:
                raise RuntimeError("Insert into laws_pdf failed.")
            return row[0]



def is_noise_line(line: str) -> bool:
    if not line:
        return True

    line = normalize_whitespace(line)

    fixed_noise_lines = {
        "2007. évi CXXVII. törvény",
        "az általános forgalmi adóról",
        "1995. évi CXVII. törvény",
        "a személyi jövedelemadóról",
        "Az Országgyűlés",
    }

    if line in fixed_noise_lines:
        return True

    noise_patterns = [
        r"^\-\s*\d+\s*\-$",                            # - 1 -
        r"^https?://",                                 # footer URL
        r"^\d+/\d+$",                                  # 1/168
        r"^Hatályos:\s*\d{4}\.\s*\d{2}\.\s*\d{2}\.",   # header validity line
        r"^Lekérdezés ideje:",
        r"^\d{4}\.\s*\d{2}\.\s*\d{2}\.\s*\d{2}:\d{2}", # 2026. 03. 21. 23:18
        r"^\d+$",                                      # standalone footnote number
        r"^\d+\.$",
        r"^az általános forgalmi adóról\d+$",          # header title with footnote number
        r"^a személyi jövedelemadóról\d+$",
    ]

    for pattern in noise_patterns:
        if re.match(pattern, line):
            return True

    return False


def is_page_footnote_start(line: str) -> bool:
    """
    Footnotes at the bottom of NJT PDFs usually start with a number followed by
    an uppercase letter, then the footnote text.
    """
    line = normalize_whitespace(line)

    if re.match(r"^\d+[A-ZÁÉÍÓÖŐÚÜŰ].*", line):
        return True

    return False


def cut_off_page_footnotes(lines: list[str]) -> list[str]:
    result = []

    for line in lines:
        if is_page_footnote_start(line):
            break
        result.append(line)

    return result


def find_structured_start(lines: list[str]) -> int:
    """
    On the first page, start parsing after the title and preamble at the first
    structural marker (part, chapter, or section).
    """
    for i, line in enumerate(lines):
        if PART_RE.match(line) or CHAPTER_RE.match(line) or SECTION_RE.match(line):
            return i
    return 0


def clean_page_lines(text: str, page_number: int) -> list[str]:
    lines = []
    previous_line = None

    for raw_line in text.splitlines():
        line = normalize_whitespace(raw_line)

        if is_noise_line(line):
            continue

        if line == previous_line:
            continue

        lines.append(line)
        previous_line = line

    # Trim the bottom footnote block on each page.
    lines = cut_off_page_footnotes(lines)

    # On the first page, start from the first real structural element.
    if page_number == 1:
        start_idx = find_structured_start(lines)
        lines = lines[start_idx:]

    return lines


def looks_like_subheading(line: str) -> bool:
    if not line:
        return False

    line = normalize_whitespace(line)

    if is_noise_line(line):
        return False

    if PART_RE.match(line):
        return False
    if CHAPTER_RE.match(line):
        return False
    if SECTION_RE.match(line):
        return False
    if SUBSECTION_RE.match(line):
        return False
    if POINT_RE.match(line):
        return False

    if "§" in line:
        return False

    # Normal sentences should not be treated as subheadings.
    if line.endswith(".") or line.endswith(";") or line.endswith(","):
        return False

    # Very long lines are unlikely to be headings.
    if len(line) > 60:
        return False

    # Lowercase starters are usually not headings.
    if line[0].islower():
        return False

    return True

def process_pdf_laws(document_id: int, pdf_path: str) -> None:
    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    pages = extract_all_pages(path)

    current_part: Optional[str] = None
    current_chapter: Optional[str] = None
    current_chapter_title: Optional[str] = None
    current_subheading: Optional[str] = None
    current_section: Optional[str] = None
    current_subsection: Optional[str] = None

    current_part_id: Optional[int] = None
    current_chapter_id: Optional[int] = None
    current_subheading_id: Optional[int] = None
    current_section_id: Optional[int] = None
    current_subsection_id: Optional[int] = None

    order_index = 1

    for page_number, page_text in pages:
        lines = clean_page_lines(page_text, page_number)
        idx = 0

        while idx < len(lines):
            line = lines[idx]

            if PART_RE.match(line):
                current_part_id = insert_laws_pdf_unit(
                    document_id=document_id,
                    parent_unit_id=None,
                    unit_type="part",
                    part_number=line,
                    chapter_number=None,
                    chapter_title=None,
                    subheading=None,
                    section_number=None,
                    subsection_number=None,
                    point_label=None,
                    content=None,
                    order_index=order_index,
                    page_number=page_number,
                )
                order_index += 1

                current_part = line
                current_chapter = None
                current_chapter_title = None
                current_subheading = None
                current_section = None
                current_subsection = None

                current_chapter_id = None
                current_subheading_id = None
                current_section_id = None
                current_subsection_id = None

                idx += 1
                continue

            if CHAPTER_RE.match(line):
                current_chapter_id = insert_laws_pdf_unit(
                    document_id=document_id,
                    parent_unit_id=current_part_id,
                    unit_type="chapter",
                    part_number=current_part,
                    chapter_number=line,
                    chapter_title=None,
                    subheading=None,
                    section_number=None,
                    subsection_number=None,
                    point_label=None,
                    content=None,
                    order_index=order_index,
                    page_number=page_number,
                )
                order_index += 1

                current_chapter = line
                current_chapter_title = None
                current_subheading = None
                current_section = None
                current_subsection = None

                current_subheading_id = None
                current_section_id = None
                current_subsection_id = None

                idx += 1
                continue

            section_match = SECTION_RE.match(line)
            if section_match:
                section_number = section_match.group(1)
                collected = []

                rest = section_match.group(2).strip()
                if rest:
                    collected.append(rest)

                idx += 1
                while idx < len(lines):
                    next_line = lines[idx]
                    if (
                        PART_RE.match(next_line)
                        or CHAPTER_RE.match(next_line)
                        or SECTION_RE.match(next_line)
                        or SUBSECTION_RE.match(next_line)
                        or POINT_RE.match(next_line)
                        or looks_like_subheading(next_line)
                    ):
                        break

                    collected.append(next_line)
                    idx += 1

                section_content = normalize_whitespace(" ".join(collected)) if collected else None
                section_content = strip_inline_footnote_markers(section_content) if section_content else None

                parent_id = current_subheading_id or current_chapter_id or current_part_id

                current_section_id = insert_laws_pdf_unit(
                    document_id=document_id,
                    parent_unit_id=parent_id,
                    unit_type="section",
                    part_number=current_part,
                    chapter_number=current_chapter,
                    chapter_title=current_chapter_title,
                    subheading=current_subheading,
                    section_number=section_number,
                    subsection_number=None,
                    point_label=None,
                    content=section_content,
                    order_index=order_index,
                    page_number=page_number,
                )
                order_index += 1

                current_section = section_number
                current_subsection = None
                current_subsection_id = None

                continue

            subsection_match = SUBSECTION_RE.match(line)
            if subsection_match:
                subsection_number = subsection_match.group(1)
                collected = []

                rest = subsection_match.group(2).strip()
                if rest:
                    collected.append(rest)

                idx += 1
                while idx < len(lines):
                    next_line = lines[idx]
                    if (
                        PART_RE.match(next_line)
                        or CHAPTER_RE.match(next_line)
                        or SECTION_RE.match(next_line)
                        or SUBSECTION_RE.match(next_line)
                        or POINT_RE.match(next_line)
                        or looks_like_subheading(next_line)
                    ):
                        break

                    collected.append(next_line)
                    idx += 1

                content = normalize_whitespace(" ".join(collected)) if collected else None
                content = strip_inline_footnote_markers(content) if content else None

                current_subsection_id = insert_laws_pdf_unit(
                    document_id=document_id,
                    parent_unit_id=current_section_id,
                    unit_type="subsection",
                    part_number=current_part,
                    chapter_number=current_chapter,
                    chapter_title=current_chapter_title,
                    subheading=current_subheading,
                    section_number=current_section,
                    subsection_number=subsection_number,
                    point_label=None,
                    content=content,
                    order_index=order_index,
                    page_number=page_number,
                )
                order_index += 1

                current_subsection = subsection_number
                continue

            point_match = POINT_RE.match(line)
            if point_match:
                point_label = point_match.group(1)
                collected = []

                rest = point_match.group(2).strip()
                if rest:
                    collected.append(rest)

                idx += 1
                while idx < len(lines):
                    next_line = lines[idx]
                    if (
                        PART_RE.match(next_line)
                        or CHAPTER_RE.match(next_line)
                        or SECTION_RE.match(next_line)
                        or SUBSECTION_RE.match(next_line)
                        or POINT_RE.match(next_line)
                        or looks_like_subheading(next_line)
                    ):
                        break

                    collected.append(next_line)
                    idx += 1

                content = normalize_whitespace(" ".join(collected)) if collected else None
                content = strip_inline_footnote_markers(content) if content else None
                parent_id = current_subsection_id or current_section_id

                insert_laws_pdf_unit(
                    document_id=document_id,
                    parent_unit_id=parent_id,
                    unit_type="point",
                    part_number=current_part,
                    chapter_number=current_chapter,
                    chapter_title=current_chapter_title,
                    subheading=current_subheading,
                    section_number=current_section,
                    subsection_number=current_subsection,
                    point_label=point_label,
                    content=content,
                    order_index=order_index,
                    page_number=page_number,
                )
                order_index += 1
                continue

            if looks_like_subheading(line):
                current_subheading_id = insert_laws_pdf_unit(
                    document_id=document_id,
                    parent_unit_id=current_chapter_id,
                    unit_type="subheading",
                    part_number=current_part,
                    chapter_number=current_chapter,
                    chapter_title=current_chapter_title,
                    subheading=line,
                    section_number=None,
                    subsection_number=None,
                    point_label=None,
                    content=None,
                    order_index=order_index,
                    page_number=page_number,
                )
                order_index += 1

                if current_chapter and current_chapter_title is None:
                    current_chapter_title = line

                current_subheading = line
                current_section = None
                current_subsection = None
                current_section_id = None
                current_subsection_id = None

                idx += 1
                continue

            insert_laws_pdf_unit(
                document_id=document_id,
                parent_unit_id=None,
                unit_type="footnote",
                part_number=current_part,
                chapter_number=current_chapter,
                chapter_title=current_chapter_title,
                subheading=current_subheading,
                section_number=current_section,
                subsection_number=current_subsection,
                point_label=None,
                content=line,
                order_index=order_index,
                page_number=page_number,
            )
            order_index += 1
            idx += 1

def strip_inline_footnote_markers(text: Optional[str]) -> Optional[str]:
    if not text:
        return text

    text = normalize_whitespace(text)

    # Example: "3 E torveny ..." -> "E torveny ..."
    text = re.sub(r"^(\d+)\s+", "", text)

    # Example: "(1)4 Belfold ..." -> "(1) Belfold ..."
    text = re.sub(r"^(\(\d+[a-z]?\))(\d+)\s*", r"\1 ", text)

    # Example: "b) 5 egyebkent ..." -> "b) egyebkent ..."
    text = re.sub(r"^([a-z]{1,2}\))\s*(\d+)\s*", r"\1 ", text)

    return normalize_whitespace(text)

def reset_pdf_tables() -> None:
    query = """
    TRUNCATE TABLE pdf_chunks, laws_pdf, laws_metadata_pdf
    RESTART IDENTITY CASCADE;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
        conn.commit()

    print("PDF tables deleted, ID counters reset.")

def process_pdf(pdf_path: str) -> int:
    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    first_page_text = extract_first_page_text(path)
    title, valid_from, valid_to = extract_title_and_validity(first_page_text)

    inserted_id = insert_law_metadata(
        title=title,
        source_file_name=path.name,
        valid_from=valid_from,
        valid_to=valid_to,
    )

    process_pdf_laws(document_id=inserted_id, pdf_path=pdf_path)

    process_pdf_chunks(document_id=inserted_id)

    process_pdf_big_chunks(document_id=inserted_id)

    print(f"Inserted: id={inserted_id}, title={title}")
    return inserted_id