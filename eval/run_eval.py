# eval/run_eval.py

import json
from pathlib import Path
from typing import List

import httpx

API_BASE = "http://127.0.0.1:8000"


def load_cases(path: str = "eval/cases.json"):
    p = Path(path)
    if not p.exists():
        print(f"[eval] cases file not found at {p.resolve()}")
        return []
    with p.open("r", encoding="utf-8") as f:
        cases = json.load(f)
    print(f"[eval] loaded {len(cases)} cases from {p}")
    return cases


def normalize(text: str) -> str:
    return text.lower()


def check_answer_contains(answer: str, must_contain: List[str]) -> bool:
    ans = normalize(answer)
    return all(term.lower() in ans for term in must_contain)


async def run_eval():
    cases = load_cases()
    if not cases:
        print("[eval] no cases found, exiting.")
        return
    total = len(cases)
    correct = 0

    timeout = httpx.Timeout(180.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        for case in cases:
            course_id = case["course_id"]
            query = case["query"]
            must_contain = case.get("must_contain", [])

            resp = await client.post(
                f"{API_BASE}/courses/{course_id}/qa",
                json={"query": query, "top_k": 6},
            )
            resp.raise_for_status()
            data = resp.json()

            answer = data.get("answer") or ""
            ok = check_answer_contains(answer, must_contain)

            print(f"Q: {query}")
            print(f"A: {answer}")
            print(f"OK: {ok}\n")

            if ok:
                correct += 1

    accuracy = correct / total if total > 0 else 0.0
    print(f"Total cases: {total}, Correct: {correct}, Accuracy: {accuracy:.2%}")


if __name__ == "__main__":
    import asyncio

    print("[eval] starting eval...")
    asyncio.run(run_eval())
    print("[eval] done.")
