# app/retrieval/retriever.py

from typing import List, Dict, Any

from app.storage.chroma_client import get_collection


def retrieve(
    course_id: str,
    query_embedding: List[float],
    top_k: int = 6,
    filters: Dict[str, Any] | None = None,
):
    """
    Retrieve top_k chunks from Chroma for a given course and query embedding.
    `filters` can further constrain on metadata (e.g., source_type, section).
    """
    collection = get_collection()

    # Base filter: always restrict to this course
    chroma_filter: Dict[str, Any] = {"course_id": course_id}

    # Merge additional filters (if provided)
    if filters:
        chroma_filter.update(filters)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=chroma_filter,
    )

    docs = []
    if results["documents"]:
        for i in range(len(results["documents"][0])):
            docs.append(
                {
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i],
                }
            )

    return docs
