from typing import Optional, List, Dict, Any

from fastapi import FastAPI, UploadFile, File, Form
from pydantic import BaseModel

from app.llm.ollama_client import chat_llm, embed_texts
from app.storage.chroma_client import get_collection
from app.ingestion.text_ingestor import ingest_text, ingest_file
from app.retrieval.qa_service import answer_question
import time
from app.utils.event_logger import log_event
from app.analytics.stats import compute_stats
from fastapi.middleware.cors import CORSMiddleware

# Creates the app object Uvicorn will run.
app = FastAPI(
    title="UniContext",
    description="Local LLM Context Pipeline for Course Notes",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Defines a Pydantic model for the request body.
class LLMTestRequest(BaseModel):
    # The prompt is a string that the user will input.
    prompt: str

class DebugStoreRequest(BaseModel):
    text: str
    course_id: str = "demo-course"
    source_name: str = "debug"
    source_type: str = "misc"
    section: Optional[str] = None


class DebugSearchRequest(BaseModel):
    query: str
    course_id: str = "demo-course"
    top_k: int = 3

class IngestTextRequest(BaseModel):
    content: str
    source_name: str = "inline_text"
    source_type: str = "misc"
    section: Optional[str] = None
    tags: List[str] = []
    max_tokens: int = 500
    overlap: int = 100

class QARequest(BaseModel):
    query: str
    top_k: int = 6
    filters: Optional[Dict[str, Any]] = None



@app.get("/health")
async def health_check():
    # Returns a JSON response with the status "ok".
    return {"status": "ok"}


@app.post("/llm-test")
async def llm_test(req: LLMTestRequest):
    # Calls the chat_llm function to get the reply from the LLM.
    reply = await chat_llm(req.prompt)
    return {"prompt": req.prompt, "reply": reply}


import uuid

@app.post("/debug/store")
async def debug_store(req: DebugStoreRequest):
    """
    Debug endpoint:
        - Takes raw text + a course id.
        - Embeds the text.
        - Stores it as a single “chunk” in your Chroma collection.
    """
    # 1) Create a chunk id
    doc_id = str(uuid.uuid4())

    # 2) Get embedding
    [embedding] = await embed_texts([req.text])

    # 3) Prepare metadata
    metadata = {
        "doc_id": doc_id,
        "course_id": req.course_id,
        "source_type": req.source_type,
        "source_name": req.source_name,
        "section": req.section,
    }

    # 4) Store in Chroma
    collection = get_collection()
    collection.add(
        ids=[doc_id],
        documents=[req.text],
        metadatas=[metadata],
        embeddings=[embedding],
    )

    return {
        "status": "stored",
        "doc_id": doc_id,
        "metadata": metadata,
    }

@app.post("/debug/search")
async def debug_search(req: DebugSearchRequest):
    """
    Debug endpoint:
    - embeds the query
    - runs a Chroma vector search
    - returns top_k matches with their metadata and distances
    """
    # 1) Embed the query
    [q_embedding] = await embed_texts([req.query])

    # 2) Query Chroma, filtering by course_id
    collection = get_collection()
    results = collection.query(
        query_embeddings=[q_embedding],
        n_results=req.top_k,
        where={"course_id": req.course_id},
    )

    # 3) Normalize output
    docs = []
    if results["documents"]:
        for i in range(len(results["documents"][0])):
            docs.append({
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i],
            })

    return {
        "query": req.query,
        "results": docs,
    }

@app.post("/courses/{course_id}/ingest/text")
async def ingest_text_endpoint(course_id: str, req: IngestTextRequest):
    """
    Ingest a block of text for a specific course.
    - splits into chunks
    - embeds them
    - stores them in Chroma with rich metadata
    """
    result = await ingest_text(
        course_id=course_id,
        text=req.content,
        source_name=req.source_name,
        source_type=req.source_type,
        section=req.section,
        tags=req.tags,
        max_tokens=req.max_tokens,
        overlap=req.overlap,
    )
    log_event(
        {
            "type": "ingest_text",
            "course_id": course_id,
            "source_name": req.source_name,
            "source_type": req.source_type,
            "section": req.section,
            "inserted": result.get("inserted", 0),
        }
    )
    return result

@app.post("/courses/{course_id}/qa")
async def qa_endpoint(course_id: str, req: QARequest):
    """
    Course-aware Q&A endpoint powered by local LLM + Chroma.
    """
    start = time.perf_counter()
    resp = await answer_question(
        course_id=course_id,
        question=req.query,
        top_k=req.top_k,
        filters=req.filters,
    )
    duration_ms = (time.perf_counter() - start) * 1000.0
    contexts = resp.get("contexts", []) or []
    best_distance = None
    if contexts:
        # if distance is present, get the best (smallest)
        dists = [c.get("distance") for c in contexts if c.get("distance") is not None]
        if dists:
            best_distance = min(dists)

    retrieval_stats = resp.get("retrieval_stats", {}) or {}
    # Log QA event
    log_event(
        {
            "type": "qa",
            "course_id": course_id,
            "query": req.query,
            "top_k": req.top_k,
            "num_contexts": len(contexts),
            "best_distance": best_distance,
            "guardrail_triggered": retrieval_stats.get("guardrail_triggered"),
            "guardrail_reason": retrieval_stats.get("reason"),
            "latency_ms": duration_ms,
        }
    )
    return resp

@app.post("/courses/{course_id}/ingest/file")
async def ingest_file_endpoint(
    course_id: str,
    file: UploadFile = File(...),
    source_type: str = Form("misc"),
    section: str | None = Form(None),
    tags: str | None = Form(None),  # comma-separated tags
    max_tokens: int = Form(500),
    overlap: int = Form(100),
):
    """
    Ingest an uploaded file (PDF) for a specific course.
    - parses file to text
    - splits into chunks
    - embeds and stores in Chroma
    """
    tag_list = [t.strip() for t in tags.split(",")] if tags else None

    result = await ingest_file(
        course_id=course_id,
        file=file,
        source_type=source_type,
        section=section,
        tags=tag_list,
        max_tokens=max_tokens,
        overlap=overlap,
    )
    log_event(
        {
            "type": "ingest_file",
            "course_id": course_id,
            "source_name": file.filename,
            "source_type": source_type,
            "section": section,
            "inserted": result.get("inserted", 0),
        }
    )
    return result


@app.get("/admin/stats")
async def admin_stats():
    """
    Basic analytics over logged events:
    - qa counts, guardrail rate, avg latency
    - ingest counts & chunks per course
    """
    stats = compute_stats()

    # Convert Counters/defaultdicts to normal dicts for JSON
    return {
        "qa_total": stats["qa_total"],
        "qa_per_course": dict(stats["qa_per_course"]),
        "qa_guardrail_trigger_rate": stats["qa_guardrail_trigger_rate"],
        "qa_avg_latency_ms": stats["qa_avg_latency_ms"],
        "qa_avg_best_distance": stats["qa_avg_best_distance"],
        "ingest_total": stats["ingest_total"],
        "ingest_per_course": dict(stats["ingest_per_course"]),
        "chunks_per_course": dict(stats["chunks_per_course"]),
    }

