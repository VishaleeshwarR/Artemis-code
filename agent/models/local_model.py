"""Local model generator wrapper with Ollama /api/chat and OpenRouter fallback."""
import os
import time
import requests
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

OLLAMA_URL = "http://localhost:11434/api/chat"
LOCAL_MODEL = "qwen2.5-coder:7b"

# Configure OpenRouter fallback
api_key = os.getenv("OPENROUTER_API_KEY")
openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
) if api_key else None

FALLBACK_MODELS = [
    "google/gemma-3-27b-it:free",
    "meta-llama/llama-3.1-8b-instruct:free",
    "openai/gpt-4o-mini",
    "meta-llama/llama-3.3-70b-instruct",
]


def generate(messages, retries=2):
    """Call Ollama /api/chat with the given message list, falling back to OpenRouter if offline.

    Args:
        messages: list of dicts {"role": "system"|"user"|"assistant", "content": "..."}
        retries: connection retry count for Ollama
    """
    # 1. Try local Ollama first
    for attempt in range(retries + 1):
        try:
            response = requests.post(
                OLLAMA_URL,
                json={
                    "model": LOCAL_MODEL,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": 0.2,
                        "num_predict": 2048,
                        "top_p": 0.8,
                        "repeat_penalty": 1.1,
                        "num_ctx": 8192
                    }
                },
                timeout=30  # shorter timeout for local failover
            )
            response.raise_for_status()
            data = response.json()

            if "message" in data:
                return data["message"]["content"]
            elif "error" in data:
                raise Exception(f"Ollama error: {data['error']}")
            else:
                raise Exception(f"Unexpected response: {data}")

        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            if attempt < retries:
                print(f"  Local Ollama connection failed, retrying in 2s... ({attempt + 1}/{retries})")
                time.sleep(2)
            else:
                print("  Local Ollama is offline. Grabbing fallback from OpenRouter...")
                break
        except Exception as e:
            print(f"  Ollama encountered an error: {e}. Trying fallback...")
            break

    # 2. Try OpenRouter fallback if local failed and API key is present
    if not openrouter_client:
        raise Exception(
            "Local Ollama is offline and no OPENROUTER_API_KEY was found in .env!\n"
            "Please run 'ollama serve' or add a valid OPENROUTER_API_KEY to your .env file."
        )

    last_error = None
    for model in FALLBACK_MODELS:
        for attempt in range(3):
            try:
                print(f"  [OpenRouter Fallback] Querying {model}... (attempt {attempt + 1})")
                response = openrouter_client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=0.2,
                    max_tokens=2500,
                    timeout=60
                )
                return response.choices[0].message.content
            except Exception as err:
                last_error = err
                err_str = str(err)
                if "429" in err_str:
                    wait = 2 ** (attempt + 1)
                    time.sleep(wait)
                else:
                    break
        print(f"  Model {model} failed on OpenRouter. Trying next model...")

    raise Exception(f"All fallback models on OpenRouter failed. Last error: {last_error}")