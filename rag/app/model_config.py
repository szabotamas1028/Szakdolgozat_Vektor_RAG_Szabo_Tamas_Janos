import os


# Supported model names
ALLOWED_LLM_MODELS = [
    "qwen3:8b",
    "phi4-mini",
    "aya-expanse:8b",
    "gemma3:4b"
]

# Tokenizer choices
ALLOWED_TOKENIZER_MODELS = [
    "Qwen/Qwen3-8B",
    "microsoft/Phi-4-mini-instruct"
]


# Pick defaults from the environment, then fall back to the first allowed value.
_current_llm_model = os.getenv("OLLAMA_LLM_MODEL", "qwen3:8b")
_current_tokenizer_model = os.getenv("TOKENIZER_MODEL_NAME", "Qwen/Qwen3-8B")

if _current_llm_model not in ALLOWED_LLM_MODELS:
    _current_llm_model = ALLOWED_LLM_MODELS[0]

if _current_tokenizer_model not in ALLOWED_TOKENIZER_MODELS:
    _current_tokenizer_model = ALLOWED_TOKENIZER_MODELS[0]


def get_current_llm_model() -> str:
    return _current_llm_model


def get_current_tokenizer_model() -> str:
    return _current_tokenizer_model


# Return both the active configuration and the allowed values for the UI/API.
def get_model_config() -> dict:
    return {
        "current": {
            "llm_model": _current_llm_model,
            "tokenizer_model": _current_tokenizer_model,
        },
        "available": {
            "llm_models": ALLOWED_LLM_MODELS,
            "tokenizer_models": ALLOWED_TOKENIZER_MODELS,
        },
    }

# Set up the embedding service based on the current configuration
def set_model_config(llm_model: str | None = None, tokenizer_model: str | None = None) -> dict:
    global _current_llm_model, _current_tokenizer_model

    if llm_model is not None:
        if llm_model not in ALLOWED_LLM_MODELS:
            raise ValueError(f"Nem engedélyezett LLM modell: {llm_model}")
        _current_llm_model = llm_model

    if tokenizer_model is not None:
        if tokenizer_model not in ALLOWED_TOKENIZER_MODELS:
            raise ValueError(f"Nem engedélyezett tokenizer modell: {tokenizer_model}")
        _current_tokenizer_model = tokenizer_model

    return get_model_config()