# extraction/

Ingest pipeline as a LangGraph StateGraph:
dedupe -> extract_text -> classify -> extract -> validate -> store_and_index.

- State is a typed model; nodes are small async functions in nodes.py, wiring in graph.py.
- classify: local zero-shot model first (local_classifier.py); call Claude Haiku only
  when confidence < LOCAL_CLASSIFIER_THRESHOLD.
- validate: on Pydantic ValidationError go back to extract with the error message,
  max 2 retries, then status needs_review with a readable reason.
- Checkpointer: Postgres, thread id = document sha256, so an interrupted import resumes.
- Do not import retrieval/. Indexing goes through the Indexer protocol in ports.py.
- The Hugging Face model is loaded once (lazy singleton) and run in asyncio.to_thread.
- Scans (< 50 chars per page on average) are sent to Claude as page images.
