# UniContext

UniContext is a local LLM context pipeline for course notes. It ingests syllabi,
lecture notes, assignments, and FAQs, builds embeddings, and exposes a
course-aware Q&A API backed by a local LLM (Ollama) and ChromaDB.

## Current status

- [x] FastAPI service with health check
- [x] Working connection to Ollama chat via `/llm-test`
- [ ] Embedding + Chroma integration
- [ ] Ingestion endpoints
- [ ] Course-aware Q&A
- [ ] Evaluation harness & basic UI
