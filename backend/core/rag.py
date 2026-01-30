"""
RAG (Retrieval Augmented Generation) Engine
Connects to your PDF Ask & Answer backend (server /ask API) for retrieval.

Set PDF_RAG_API_URL (e.g. http://127.0.0.1:8080) to point to your PDF server.
"""
from typing import List, Dict, Any, Optional
import os
import asyncio

# Optional: use requests for sync HTTP; we run it in executor for async
try:
    import requests
except ImportError:
    requests = None


# Base URL of your PDF Ask & Answer server (same app that has /ask, /search, Qdrant)
# Use a browser-safe port (e.g. 8080); 6000 is blocked by Chrome (ERR_UNSAFE_PORT).
PDF_RAG_API_URL_ENV = os.getenv("PDF_RAG_API_URL", os.getenv("ASK_ANSWER_API_URL", "http://192.168.121.23:8080")).strip()


class RAGEngine:
    """
    RAG engine that retrieves context from your PDF Ask & Answer backend.
    Uses the server's /ask endpoint (same embeddings and Qdrant as your PDF app).
    """

    def __init__(self, base_url: Optional[str] = None, timeout: int = 30):
        self.base_url = (base_url or PDF_RAG_API_URL_ENV).rstrip("/")
        self.timeout = timeout

    async def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Retrieve top-k relevant chunks from your PDF Ask & Answer backend.
        Returns list of {"content": text, "score": float, "filename", "pdf_id", "chunk_index", ...}.
        """
        if not (query or "").strip():
            return []
        if not self.base_url:
            print("[RAGEngine] PDF_RAG_API_URL / ASK_ANSWER_API_URL not set; skipping retrieval.")
            return []

        url = f"{self.base_url}/ask"
        payload = {"query": query.strip(), "top_k": max(1, min(20, top_k))}

        try:
            if requests is None:
                print("[RAGEngine] Install 'requests' to call the Ask & Answer API.")
                return []

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(url, json=payload, timeout=self.timeout),
            )
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            print(f"[RAGEngine] Ask API request failed: {e}")
            return []

        chunks = data.get("chunks") or []

        # Map server chunk shape to what llm_router expects: "content" + optional "score"
        results: List[Dict[str, Any]] = []
        for c in chunks:
            text = c.get("text") or c.get("content") or ""
            if not text:
                continue
            results.append({
                "content": text,
                "score": c.get("score"),
                "filename": c.get("filename"),
                "pdf_id": c.get("pdf_id"),
                "chunk_index": c.get("chunk_index"),
                "meta_data": c,
            })
        return results
