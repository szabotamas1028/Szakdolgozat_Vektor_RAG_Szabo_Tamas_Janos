import os
import time
import requests


"""
This module provides utility functions to ensure that the Ollama server is available and that the required models are present. 
It includes functions to wait for the server, check for model existence, pull models if needed, and verify that the model is ready for use.
"""

# Poll the Ollama API until it responds or the timeout expires.
def wait_for_ollama(timeout_seconds: int = 300) -> None:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    tags_url = f"{base_url}/api/tags"

    start_time = time.time()

    while True:
        try:
            response = requests.get(tags_url, timeout=5)
            response.raise_for_status()
            print("Ollama is available.")
            return
        except Exception as e:
            if time.time() - start_time > timeout_seconds:
                raise TimeoutError(f"Ollama did not become available in time: {e}")
            print("Waiting for Ollama...")
            time.sleep(2)


# Check model availability.
def ollama_model_exists(model_name: str) -> bool:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    tags_url = f"{base_url}/api/tags"

    response = requests.get(tags_url, timeout=10)
    response.raise_for_status()

    data = response.json()
    models = data.get("models", [])

    candidates = {
        model_name,
        f"{model_name}:latest",
    }

    for model in models:
        name = model.get("name", "")
        model_field = model.get("model", "")
        if name in candidates or model_field in candidates:
            return True

    return False


# Request the server to pull the model if missing.
def pull_ollama_model(model_name: str) -> None:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    pull_url = f"{base_url}/api/pull"

    print(f"Pulling Ollama model: {model_name}")

    response = requests.post(
        pull_url,
        json={
            "model": model_name,
            "stream": False,
        },
        timeout=3600,
    )
    response.raise_for_status()

    data = response.json()
    print(f"Ollama pull response: {data}")


# This makes the whole proccess. Wait, check, pull, and verify.
def ensure_ollama_model(model_name: str) -> None:
    wait_for_ollama()

    if ollama_model_exists(model_name):
        print(f"Ollama model already present: {model_name}")
        return

    pull_ollama_model(model_name)

    if not ollama_model_exists(model_name):
        raise RuntimeError(f"Model was pulled but is still not visible: {model_name}")

    print(f"Ollama model is ready: {model_name}")