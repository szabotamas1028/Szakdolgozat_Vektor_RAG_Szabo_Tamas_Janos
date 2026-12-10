FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir \
    "psycopg[binary]" \
    requests \
    beautifulsoup4 \
    pdfplumber \
    langchain-ollama \
    pgvector

COPY app /app

CMD ["python", "/app/main.py"]