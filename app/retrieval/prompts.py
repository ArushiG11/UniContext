from typing import List, Dict


def build_prompt(
    question: str,
    contexts: List[Dict],
    max_chars: int = 8000,
) -> str:
    """
    Build a grounded prompt from retrieved contexts and the user's question.
    """
    parts = []
    for c in contexts:
        text = c["text"]
        md = c["metadata"]

        header = (
            f"[{md.get('source_type')} - {md.get('source_name')} - "
            f"section={md.get('section')}]"
        )
        parts.append(header + "\n" + text)

    context_block = "\n\n---\n\n".join(parts)

    # Truncate if too long to avoid blowing up context window
    if len(context_block) > max_chars:
        context_block = context_block[:max_chars]

    prompt = f"""You are a helpful course assistant. Answer the question using ONLY the context below.

    CONTEXT:
    {context_block}

    QUESTION:
    {question}

    If the context does not clearly contain the answer, say you are not sure
    and suggest where the student might look (e.g., 'check Week 3 slides' or 'ask the instructor')."""
    return prompt
