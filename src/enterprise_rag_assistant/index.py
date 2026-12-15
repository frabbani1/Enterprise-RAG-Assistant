import hashlib
import json
import time
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from ingest import chunk, load_config, load_pages

load_dotenv()

CACHE = Path(__file__).parent / "embed_cache.json"


def text_key(text):
    return hashlib.sha1(text.encode()).hexdigest()


def embed(chunks, config):
    gemini = genai.Client()
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}

    for n, chunk in enumerate(chunks, 1): #noqa
        key = text_key(chunk.text)
        if key in cache:
            continue

        for attempt in range(5):
            try:
                result = gemini.models.embed_content(
                    model=config["embed_model"], contents=chunk.text
                )
                cache[key] = result.embeddings[0].values
                break
            except Exception as e:  # noqa
                print("retry ", attempt, str(e)[:200])
                time.sleep(20)
        else:
            CACHE.write_text(json.dumps(cache))
            raise RuntimeError("embedding failed 5 times")

        if n % 20 == 0:
            CACHE.write_text(json.dumps(cache))
            print(n, "of", len(chunks))
    CACHE.write_text(json.dumps(cache))
    vectors = np.array([cache[text_key(chunk.text)] for chunk in chunks])
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


if __name__ == "__main__":
    config = load_config()
    pages = load_pages()
    chunks = chunk(pages, config)
    vectors = embed(chunks, config)
    print("vectors: ", vectors.shape)
