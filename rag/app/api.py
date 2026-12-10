from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from service import answer_question, get_available_documents, tokenize_input
from rag_test import run_rag_tests
from model_config import get_model_config, set_model_config
from ollama_setup import ensure_ollama_model

app = FastAPI(title="Law RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


class DocumentResponse(BaseModel):
    id: int
    title: str
    source_file_name: str | None = None
    valid_from: str | None = None
    valid_to: str | None = None


class TokenizeRequest(BaseModel):
    text: str


class TokenizeResponse(BaseModel):
    tokenizer_model: str
    token_count: int
    token_ids: list[int]
    tokens: list[str]
    raw_tokens: list[str]


class ModelConfigResponse(BaseModel):
    current: dict
    available: dict


class ModelConfigUpdateRequest(BaseModel):
    llm_model: str | None = None
    tokenizer_model: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/documents", response_model=list[DocumentResponse])
def documents():
    return get_available_documents()


@app.get("/model-config", response_model=ModelConfigResponse)
def model_config():
    return get_model_config()


@app.post("/model-config", response_model=ModelConfigResponse)
def update_model_config(req: ModelConfigUpdateRequest):
    try:
        config = set_model_config(
            llm_model=req.llm_model,
            tokenizer_model=req.tokenizer_model,
        )

        if req.llm_model:
            ensure_ollama_model(req.llm_model)

        return config
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    result = answer_question(req.question)
    return AskResponse(answer=result["answer"])


@app.post("/tokenize", response_model=TokenizeResponse)
def tokenize(req: TokenizeRequest):
    result = tokenize_input(req.text)
    return TokenizeResponse(
        tokenizer_model=result["tokenizer_model"],
        token_count=result["token_count"],
        token_ids=result["token_ids"],
        tokens=result["tokens"],
        raw_tokens=result["raw_tokens"],
    )

@app.post("/rag-test")
def rag_test(limit: int | None = None):
    return run_rag_tests(limit=limit)