from functools import lru_cache

from transformers import AutoTokenizer


# Cache tokenizers in memory to avoid repeated loading and speed up tokenization.
@lru_cache(maxsize=8)
def get_tokenizer(tokenizer_model_name: str):
    return AutoTokenizer.from_pretrained(
        tokenizer_model_name,
        trust_remote_code=True,
    )

# Set up the embedding service based on the current configuration
def tokenize_text(text: str, tokenizer_model_name: str) -> dict:
    tokenizer = get_tokenizer(tokenizer_model_name)

    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_attention_mask=False,
        return_token_type_ids=False,
        return_offsets_mapping=True,
    )

    token_ids = encoded["input_ids"]
    raw_tokens = tokenizer.convert_ids_to_tokens(token_ids)

    offsets = encoded["offset_mapping"]
    tokens = [text[start:end] for start, end in offsets]

    return {
        "tokenizer_model": tokenizer_model_name,
        "token_count": len(token_ids),
        "token_ids": token_ids,
        "tokens": tokens,
        "raw_tokens": raw_tokens,
    }