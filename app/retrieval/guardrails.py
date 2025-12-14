from typing import List, Dict, Tuple, Optional


def check_retrieval_quality(
    contexts: List[Dict],
    min_docs: int = 1,
    max_distance: float = 0.5,
) -> Tuple[bool, Optional[str]]:
    """
    Simple guardrail:
    - require at least `min_docs` results
    - require best (smallest) distance <= max_distance

    Returns (ok, reason_if_not_ok).
    """
    if len(contexts) < min_docs:
        return False, "not_enough_docs"

    # Chroma distances: lower = more similar (if cosine)
    best_distance = min(c["distance"] for c in contexts)
    if best_distance > max_distance:
        return False, "low_similarity"

    return True, None
