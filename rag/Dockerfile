FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir \
    sentencepiece \
    transformers \
    fastapi \
    uvicorn[standard] \
    langchain \
    langchain-ollama \
    langchain-postgres \
    psycopg[binary] \
    pgvector \
    flashrank \
    langchain-community

COPY app /app

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]