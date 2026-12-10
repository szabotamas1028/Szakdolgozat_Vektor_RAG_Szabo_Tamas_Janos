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


def decrees_to_db(results):
    """
    Insert scraped decree rows into the decrees table.
    If a row already exists for the same (law_metadata_id, order_index),
    update the existing record instead.
    """
    insert_sql = """
    INSERT INTO decrees (
        law_metadata_id,
        subtitle,
        section_number,
        content,
        order_index
    )
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (law_metadata_id, order_index) DO UPDATE
    SET
        subtitle = EXCLUDED.subtitle,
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
                        item.get("subtitle"),
                        item.get("section_number"),
                        item["content"],
                        item["order_index"],
                    ),
                )
        conn.commit()


def extract_text_without_jel(start_tag: Tag) -> list[str]:
    """
    Extract text from <p> tags inside a decree block, but remove the
    numbering span (.jel) first so it does not appear in the content.
    """
    parts = []

    for p in start_tag.find_all("p"):
        p_copy = BeautifulSoup(str(p), "html.parser")
        for span in p_copy.find_all("span", class_="jel"):
            span.decompose()
        text = p_copy.get_text(" ", strip=True)
        if text:
            parts.append(text)

    return parts


def collect_decree_content_between(start_tag: Tag) -> str:
    """
    Collect the content belonging to one decree point
    """
    content_parts = []

    # Include text directly inside the opening decree block
    content_parts.extend(extract_text_without_jel(start_tag))

    sibling = start_tag.next_sibling

    while sibling:
        if isinstance(sibling, Tag):
            sibling_classes = sibling.get("class", [])

            # Stop when the next decree point starts
            if "hatpontNyito" in sibling_classes:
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


def scrape_decree(link, law_metadata_id):
    """
    Scrape a single decree page and return structured point-level records.
    Extracts subtitle, point number, content, and order index for each
    detected hatpontNyito block.
    """
    try:
        response = requests.get(link, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Hiba a letöltésnél: {link} -> {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    body = soup.body if soup.body else soup

    current_subtitle = None
    order_index = 1
    results = []

    # Walk through the whole page in document order
    for el in body.descendants:
        if not isinstance(el, Tag):
            continue

        classes = el.get("class", [])

        # Store the current subtitle of the decree
        if "jogszabalySubtitle" in classes:
            current_subtitle = el.get_text(" ", strip=True)

        # Start of a decree point block
        elif "hatpontNyito" in classes:
            jel = el.find("span", class_="jel")
            section_number = jel.get_text(" ", strip=True) if jel else None

            content = collect_decree_content_between(el)
            if not content:
                continue

            results.append(
                {
                    "law_metadata_id": law_metadata_id,
                    "subtitle": current_subtitle,
                    "section_number": section_number,
                    "content": content,
                    "order_index": order_index,
                }
            )
            order_index += 1

    return results


def save_decrees():
    """
    Load all decree links from the database, scrape each page,
    then save all extracted rows into the decrees table.
    """
    links = get_links()
    print(f"{len(links)} rekord betöltve az adatbázisból.")

    all_results = []

    for item in links:
        link = item["link"]
        law_metadata_id = item["id"]

        print(f"Feldolgozás: {law_metadata_id} - {link}")

        scraped_rows = scrape_decree(link, law_metadata_id)
        print(f"  {len(scraped_rows)} decree rekord kinyerve.")

        all_results.extend(scraped_rows)

    print(f"Összesen {len(all_results)} rekord mentése a decrees táblába.")
    decrees_to_db(all_results)
    print("Mentés kész.")