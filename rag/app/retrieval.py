import os

from langchain_ollama import OllamaEmbeddings
from langchain_postgres import PGEngine, PGVectorStore
from langchain_classic.retrievers.contextual_compression import ContextualCompressionRetriever
from langchain_community.document_compressors import FlashrankRerank

"""
This module sets up the retrieval components for the RAG application, including database connection, embedding model, vector store, retrievers and reranking.
"""

# Build a connection string from env vars.
def get_connection_string() -> str:
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST", "db")
    port = os.getenv("POSTGRES_PORT", "5432")
    dbname = os.getenv("POSTGRES_DB")

    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{dbname}"


# Configure the embedding model and Ollama endpoint.
def get_embeddings() -> OllamaEmbeddings:
    return OllamaEmbeddings(
        model=os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://ollama:11434"),
    )


# Connect to Postgres and map the vector table schema.
def get_vector_store(table_name: str = "pdf_chunks") -> PGVectorStore:
    engine = PGEngine.from_connection_string(url=get_connection_string())

    return PGVectorStore.create_sync(
        engine=engine,
        table_name=table_name,
        embedding_service=get_embeddings(),
        id_column="id",
        content_column="chunk_text",
        embedding_column="embedding",
        metadata_columns=[
            "document_id",
            "unit_id",
            "chunk_order",
            "chunk_word_count",
        ]
    )


"""Simple retrieval functions for testing 
def test_search(query: str, k: int = 8) -> None:
    store = get_vector_store()
    docs = store.similarity_search(query, k=k)

    for i, doc in enumerate(docs, start=1):
        print(f"\n--- TALÁLAT {i} ---")
        print(doc.page_content)
        print(doc.metadata)
"""

# Reranking retriever
        
# Plain similarity retriever.
def get_base_retriever(
    k: int = 10,
    table_name: str = "pdf_chunks",
):
    store = get_vector_store(table_name=table_name)

    return store.as_retriever(
        search_kwargs={
            "k": k,
            "filter": {
                "chunk_word_count": {"$gte": 20}
            },
        }
    )


# Add reranking on top of the base retriever.
def get_rerank_retriever(k: int = 10, top_n: int = 5, table_name: str = "pdf_chunks") -> ContextualCompressionRetriever:
    base_retriever = get_base_retriever(k=k, table_name=table_name)

    compressor = FlashrankRerank(
        top_n=top_n,
    )

    retriever = ContextualCompressionRetriever(
        base_retriever=base_retriever,
        base_compressor=compressor,
    )
    return retriever


"""Simple test function for reranking retriever
def test_rerank_search(query: str, k: int = 10, top_n: int = 5):
    retriever = get_rerank_retriever(k=k, top_n=top_n)
    docs = retriever.invoke(query)

    for i, doc in enumerate(docs, start=1):
        print(f"\n--- RERANK TALÁLAT {i} ---")
        print(doc.page_content)
        print(doc.metadata)
"""