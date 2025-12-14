# app/ingestion/text_ingestor.py

import uuid
from typing import List, Optional

from pathlib import Path
from fastapi import UploadFile

from app.ingestion.parsers import extract_text_from_pdf

from app.ingestion.text_splitter import simple_split
from app.llm.ollama_client import embed_texts
from app.storage.chroma_client import get_collection


async def ingest_text(
    course_id: str,
    text: str,
    source_name: str,
    source_type: str = "misc",
    section: Optional[str] = None,
    tags: Optional[List[str]] = None,
    max_tokens: int = 500,
    overlap: int = 100,
):
    """
    Ingest a long piece of text for a given course:
    - split into overlapping chunks
    - embed each chunk
    - store all chunks in Chroma with metadata
    """
    # 1) Split into chunks
    chunks = simple_split(text, max_tokens=max_tokens, overlap=overlap)
    if not chunks:
        return {"inserted": 0, "message": "No content to ingest"}

    # 2) Create IDs & metadata for each chunk
    ids: List[str] = []
    metadatas: List[dict] = []
    for idx, _chunk in enumerate(chunks):
        doc_id = str(uuid.uuid4())
        ids.append(doc_id)
        metadatas.append(
            {
                "doc_id": doc_id,
                "course_id": course_id,
                "source_type": source_type,      # e.g., 'syllabus', 'lecture', 'assignment'
                "source_name": source_name,      # e.g., 'Syllabus.pdf'
                "section": section,              # e.g., 'Week 1: Logistics'
                "chunk_index": idx,
                "tags": ", ".join(tags) if tags else "",
            }
        )

    # 3) Embed all chunks at once
    embeddings = await embed_texts(chunks)

    # 4) Store in Chroma
    collection = get_collection()
    collection.add(
        ids=ids,
        documents=chunks,
        metadatas=metadatas,
        embeddings=embeddings,
    )

    return {
        "inserted": len(ids),
        "course_id": course_id,
        "source_name": source_name,
        "source_type": source_type,
        "section": section,
    }

async def ingest_file(
    course_id: str,
    file: UploadFile,
    source_type: str = "misc",
    section: str | None = None,
    tags: list[str] | None = None,
    max_tokens: int = 500,
    overlap: int = 100,
):
    """
    Ingest an uploaded file (currently supports PDF).
    - saves file to disk
    - parses to text
    - delegates to ingest_text()
    """
    # 1) Save file to a temp location
    upload_dir = Path("uploaded_files") / course_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / file.filename
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # 2) Parse based on extension
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        text = extract_text_from_pdf(file_path)
    else:
        # you can add DOCX/PPTX later
        raise ValueError(f"Unsupported file type: {suffix}")

    # 3) Delegate to ingest_text
    return await ingest_text(
        course_id=course_id,
        text=text,
        source_name=file.filename,
        source_type=source_type,
        section=section,
        tags=tags,
        max_tokens=max_tokens,
        overlap=overlap,
    )
