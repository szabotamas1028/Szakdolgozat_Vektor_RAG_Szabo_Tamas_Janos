import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
from db import get_connection


def parse_hungarian_date(date_str):
    """
    Parse a Hungarian-style date string like '1996. 12. 31.' into a date object.
    Returns None if the input is empty or cannot be parsed.
    """
    if not date_str:
        return None

    cleaned = date_str.strip()
    if not cleaned:
        return None

    try:
        return datetime.strptime(cleaned, "%Y. %m. %d.").date()
    except ValueError:
        return None


def parse_validity(date_text):
    """
    Parse a validity date range from text.
    Examples:
    - '1996. 12. 31. – 2000. 01. 01.'
    - '1996. 12. 31. –'
    - '1996. 12. 31.'
    
    Returns:
    (valid_from, valid_to)
    """
    if not date_text:
        return None, None

    cleaned = date_text.strip()

    # Split start and end dates by dash
    if "–" in cleaned:
        parts = cleaned.split("–", 1)
    elif "-" in cleaned:
        parts = cleaned.split("-", 1)
    else:
        return parse_hungarian_date(cleaned), None

    left = parts[0].strip()
    right = parts[1].strip()

    valid_from = parse_hungarian_date(left)
    valid_to = parse_hungarian_date(right) if right else None

    return valid_from, valid_to


def scrape_metadata(url):
    """
    Scrape a search results page from NJT and extract:
    - law name
    - law link
    - validity start date
    - validity end date
    Only links with class 'now highlighted' are collected. These contain the useful laws.
    """
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    results = []

    # Find all relevant law result links
    for link in soup.find_all("a", class_="now highlighted"):
        href = link.get("href")
        title = link.get_text(strip=True)

        # The date is shown in the following span with class 'resultDate'
        date_span = link.find_next("span", class_="resultDate")
        date_text = date_span.get_text(strip=True) if date_span else None

        if href:
            valid_from, valid_to = parse_validity(date_text)

            results.append({
                "name": title,
                "link": urljoin("https://njt.hu/", href),
                "valid_from": valid_from,
                "valid_to": valid_to,
            })

    return results


def metadata_to_db(results):
    """
    Insert scraped metadata into the laws_metadata table.
    If a link already exists, update the existing record instead.
    """
    insert_sql = """
    INSERT INTO laws_metadata (name, link, valid_from, valid_to)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (link) DO UPDATE
    SET
        name = EXCLUDED.name,
        valid_from = EXCLUDED.valid_from,
        valid_to = EXCLUDED.valid_to;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            for item in results:
                cur.execute(
                    insert_sql,
                    (
                        item["name"],
                        item["link"],
                        item["valid_from"],
                        item["valid_to"],
                    ),
                )
        conn.commit()


def save_metadata():
    """
    Scrape metadata from predefined NJT search result pages,
    then save all collected records into the laws_metadata table.
    """
    urls = [
        "https://njt.hu/search/szem%C3%A9lyi%20j%C3%B6vedelemad%C3%B3:-:-:-:-:-:-:-:-:-:1/1/50",
        "https://njt.hu/search/%C3%A1ltal%C3%A1nos%20forgalmi%20ad%C3%B3:-:-:-:-:-:-:-:-:-:1/1/50",
    ]

    all_results = []

    for url in urls:
        results = scrape_metadata(url)
        all_results.extend(results)
        print(f"{len(results)} rekord kigyűjtve innen: {url}")

    metadata_to_db(all_results)
    print(f"Összesen {len(all_results)} rekord feldolgozva és elmentve.")