import os
from pathlib import Path

from web_scraper.metadata_scraper import save_metadata
from web_scraper.content_scraper import save_content
from web_scraper.decree_scraper import save_decrees
from pdf_preprocess.process_pdf import process_pdf, reset_pdf_tables
from pdf_preprocess.ollama_setup import ensure_ollama_model

from db import get_connection

PDF_DIR = Path(__file__).resolve().parent / "pdfs"
PDF_FILES = [
    "2007. évi CXXVII. törvény az általános forgalmi adóról.pdf",
    "1995. évi CXVII. törvény a személyi jövedelemadóról.pdf",
]


def env_flag(name: str, default: bool) -> bool:
    """Boolean switch from an environment variable (true/false, 1/0)."""
    value = os.getenv(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "igen"}


def pdf_tables_empty() -> bool:
    """True if no PDF document has been processed yet."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM laws_metadata_pdf;")
            return cur.fetchone()[0] == 0


# This is the main entry point of the scraper application.
def main():
    """Prepare the database: optional web scraping, then PDF processing with embeddings."""

    embed_model = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b")
    ensure_ollama_model(embed_model)

    # Switches (set them in .env):
    #   WEB_SCRAPE=true     -> scrape laws and decrees from the web (njt.hu)
    #   PDF_PROCESS=true    -> process the two PDFs in scraper/app/pdfs
    #   CLEAR_PDF_DATA=true -> delete the PDF tables first and process again
    web_scrape = env_flag("WEB_SCRAPE", False)
    pdf_process = env_flag("PDF_PROCESS", True)
    clear_pdf_data = env_flag("CLEAR_PDF_DATA", False)

    if web_scrape:
        save_metadata()
        save_content()
        save_decrees()

    if pdf_process:
        if clear_pdf_data:
            reset_pdf_tables()  # Clear existing PDF data before processing new PDFs.
        if not pdf_tables_empty():
            print("The PDF tables already contain data; skipping (CLEAR_PDF_DATA=true reprocesses them).")
            return
        for name in PDF_FILES:
            process_pdf(str(PDF_DIR / name))


if __name__ == "__main__":
    main()
