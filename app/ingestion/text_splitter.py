from typing import List


def simple_split(
    text: str,
    max_tokens: int = 500,
    overlap: int = 100,
) -> List[str]:
    """
    Very simple text splitter:
    - approximates tokens as words
    - makes chunks of at most `max_tokens` words
    - chunks overlap by `overlap` words to preserve context
    """

    # 1) Split by whitespace to get "tokens"
    words = text.split()
    if not words:
        return []

    # 2) Compute the step size:
    #    how far we move forward for the next chunk
    step = max_tokens - overlap
    if step <= 0:
        # prevent infinite loops
        step = max_tokens

    chunks: List[str] = []

    # 3) Walk through the word list in steps
    for i in range(0, len(words), step):
        chunk_words = words[i : i + max_tokens]
        if not chunk_words:
            break
        chunk = " ".join(chunk_words)
        chunks.append(chunk)

    return chunks
