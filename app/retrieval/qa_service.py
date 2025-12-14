from typing import Dict, Any, Optional

from app.llm.ollama_client import embed_texts, chat_llm
from app.retrieval.retriever import retrieve
from app.retrieval.guardrails import check_retrieval_quality
from app.retrieval.prompts import build_prompt


async def answer_question(
    course_id: str,
    question: str,
    top_k: int = 6,
    filters: Optional[Dict[str, Any]] = None,
):
    """
    Full QA pipeline:
    - embed question
    - retrieve contexts from Chroma
    - apply guardrails
    - build prompt
    - call LLM
    """
    # 1) Embed the question
    [q_embedding] = await embed_texts([question])

    # 2) Retrieve contexts
    contexts = retrieve(
        course_id=course_id,
        query_embedding=q_embedding,
        top_k=top_k,
        filters=filters,
    )

    # 3) Guardrail: is retrieval good enough?
    ok, reason = check_retrieval_quality(contexts)
    if not ok:
        return {
            "answer": (
                "I’m not fully confident I can answer this from the available course materials. "
                "Please check the syllabus or lecture slides, or refine your question."
            ),
            "contexts": contexts,
            "retrieval_stats": {
                "guardrail_triggered": True,
                "reason": reason,
                "top_k": top_k,
                "num_contexts": len(contexts),
            },
        }

    # 4) Build prompt
    prompt = build_prompt(question, contexts)

    # 5) Call LLM
    answer = await chat_llm(prompt)

    # 6) Return structured response
    return {
        "answer": answer,
        "contexts": contexts,
        "retrieval_stats": {
            "guardrail_triggered": False,
            "top_k": top_k,
            "num_contexts": len(contexts),
        },
    }
