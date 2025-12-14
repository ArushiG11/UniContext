import httpx

OLLAMA_URL = "http://localhost:11434"


async def chat_llm(prompt: str, model: str = "llama3") -> str:
    """
    Simple wrapper to call Ollama's chat endpoint:
    - Takes a prompt as input.
    - Sends an HTTP request to Ollama’s /api/chat.
    - Returns the LLM’s response text.
    - So your FastAPI routes don’t need to know about:
        - URLs, JSON structure, timeouts, etc.
        - They just call chat_llm(prompt) and get back a string.
        - Easier to swap models or backends in one place if needed
    """
    timeout = httpx.Timeout(120.0)
    # Create an asynchronous HTTP client with a 60-second timeout.
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "stream": False, # Disable streaming to get a single response.
                "options": {
                    "num_predict": 128  # cut off long rambles, faster
                },
            },
        )
        resp.raise_for_status()
        # depending on version, shape may differ slightly; adjust if needed
        # Parses the JSON response. and returns the content of the last message.
        data = resp.json()
        return data["message"]["content"]


async def embed_texts(texts: list[str], model: str = "nomic-embed-text") -> list[list[float]]:
        """
        Get embeddings for a list of texts using Ollama's embeddings endpoint.
        Returns: list of embedding vectors (one per input text).
        """
        embeddings: list[list[float]] = []
        async with httpx.AsyncClient(timeout=60.0) as client:
            for text in texts:
                resp = await client.post(
                    f"{OLLAMA_URL}/api/embeddings",
                    json={"model": model, "prompt": text},
                )
                resp.raise_for_status()
                data = resp.json()
                # Ollama returns {"embedding": [float, ...]}
                embeddings.append(data["embedding"])
        return embeddings