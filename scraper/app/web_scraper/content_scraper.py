import requests
from bs4 import BeautifulSoup, Tag

from db import get_connection


def get_links():
    """
    Load all source links from laws_metadata.
    Returns a list like: [{"id": ..., "link": ...}, ...]
    """
    query = """
    SELECT id, link
    FROM laws_metadata
    ORDER BY id;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()

    results = []
    for row in rows:
        results.append(
            {
                "id": row[0],
                "link": row[1],
            }
        )

    return results


def laws_to_db(results):
    """
    Insert scraped law rows into the laws table.
    If a row already exists for the same (law_metadata_id, order_index),
    update the existing record instead.
    """
    insert_sql = """
    INSERT INTO laws (
        law_metadata_id,
        chapter,
        chapter_title,
        subheading,
        section_number,
        content,
        order_index
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (law_metadata_id, order_index) DO UPDATE
    SET
        chapter = EXCLUDED.chapter,
        chapter_title = EXCLUDED.chapter_title,
        subheading = EXCLUDED.subheading,
        section_number = EXCLUDED.section_number,
        content = EXCLUDED.content;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            for item in results:
                cur.execute(
                    insert_sql,
                    (
                        item["law_metadata_id"],
                        item.get("chapter"),
                        item.get("chapter_title"),
                        item.get("subheading"),
                        item.get("section_number"),
                        item["content"],
                        item["order_index"],
                    ),
                )
        conn.commit()


def extract_text_without_szakasz_jel(start_tag: Tag) -> list[str]:
    """
    Extract text from <p> tags inside a block, but remove the section label
    span (.szakasz-jel) first so it does not appear in the content.
    """
    parts = []

    for p in start_tag.find_all("p"):
        p_copy = BeautifulSoup(str(p), "html.parser")
        for span in p_copy.find_all("span", class_="szakasz-jel"):
            span.decompose()
        text = p_copy.get_text(" ", strip=True)
        if text:
            parts.append(text)

    return parts


def collect_content_between(start_tag: Tag) -> str:
    """
    Collect the content belonging to one paragraph block
    """
    content_parts = []

    # Include text directly inside the opening paragraph block
    content_parts.extend(extract_text_without_szakasz_jel(start_tag))

    sibling = start_tag.next_sibling

    while sibling:
        if isinstance(sibling, Tag):
            sibling_classes = sibling.get("class", [])

            # Stop if an explicit closing block is found
            if "bekezdesZaro" in sibling_classes:
                break

            # Stop if the next paragraph block starts
            if "bekezdesNyito" in sibling_classes:
                break

            # Collect all paragraph texts between the boundaries
            for p in sibling.find_all("p"):
                text = p.get_text(" ", strip=True)
                if text:
                    content_parts.append(text)

        sibling = sibling.next_sibling

    # Remove duplicates while preserving order
    deduped = []
    seen = set()
    for item in content_parts:
        if item not in seen:
            deduped.append(item)
            seen.add(item)

    return "\n".join(deduped).strip()


def scrape_law(link, law_metadata_id):
    """
    Scrape a single law page and return structured paragraph-level records.
    Extracts chapter, chapter title, subheading, section number, content,
    and order index for each detected paragraph block.
    """
    try:
        response = requests.get(link, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Hiba a letöltésnél: {link} -> {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    body = soup.body if soup.body else soup

    current_chapter = None
    current_chapter_title = None
    current_subheading = None
    current_section_number = None
    order_index = 1

    results = []

    # Walk through the whole page in document order
    for el in body.descendants:
        if not isinstance(el, Tag):
            continue

        classes = el.get("class", [])

        # Store the current chapter number
        if "fejezet" in classes:
            current_chapter = el.get_text(" ", strip=True)

        # Store the current chapter title
        elif "fejezetCim" in classes:
            current_chapter_title = el.get_text(" ", strip=True)

        # Store the current subheading
        elif "tagoloCim" in classes:
            p = el.find("p")
            current_subheading = p.get_text(" ", strip=True) if p else el.get_text(" ", strip=True)

        # Start of a paragraph block
        elif "bekezdesNyito" in classes:
            szakasz_jel = el.find("span", class_="szakasz-jel")

            # Update current section number if this block contains one
            if szakasz_jel:
                current_section_number = szakasz_jel.get_text(" ", strip=True)

            content = collect_content_between(el)
            if not content:
                continue

            results.append(
                {
                    "law_metadata_id": law_metadata_id,
                    "chapter": current_chapter,
                    "chapter_title": current_chapter_title,
                    "subheading": current_subheading,
                    "section_number": current_section_number,
                    "content": content,
                    "order_index": order_index,
                }
            )
            order_index += 1

    return results


def save_content():
    """
    Load all law links from the database, scrape each page,
    then save all extracted rows into the laws table.
    """
    links = get_links()
    print(f"{len(links)} rekord betöltve az adatbázisból.")

    all_results = []

    for item in links:
        link = item["link"]
        law_metadata_id = item["id"]

        print(f"Feldolgozás: {law_metadata_id} - {link}")

        scraped_rows = scrape_law(link, law_metadata_id)
        print(f"  {len(scraped_rows)} rekord kinyerve.")

        all_results.extend(scraped_rows)

    print(f"Összesen {len(all_results)} rekord mentése a laws táblába.")
    laws_to_db(all_results)
    print("Mentés kész.")