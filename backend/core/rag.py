"""
RAG (Retrieval Augmented Generation) Engine
Handles document indexing and retrieval using Qdrant as vector DB.

By default this connects to a local Qdrant instance
(e.g. Docker container on http://localhost:6333).
"""
from typing import List, Dict, Any, Optional
import os
# from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels


class RAGEngine:
    """RAG engine backed by Qdrant for vector search."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        collection_name: str = "chatbot_rag",
    ):
        self.model_name = model_name
        self.collection_name = collection_name
        self.embedding_model = None  # type: Optional[SentenceTransformer]

        # Qdrant configuration (local by default)
        self.qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        self.qdrant_api_key = os.getenv("QDRANT_API_KEY") or None

        self.client = QdrantClient(
            url=self.qdrant_url,
            api_key=self.qdrant_api_key,
        )

        # Initialize
        self._load_model()
        self._ensure_collection()

    def _load_model(self) -> None:
        """Load sentence transformer model used for embeddings."""
        self.embedding_model = None
        # try:
        #     self.embedding_model = SentenceTransformer(self.model_name)
        # except Exception as exc:
        #     print("Error loading embedding model:", exc)
        #     # Fallback to a simpler model
        #     self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    def _ensure_collection(self) -> None:
        """Create the Qdrant collection if it does not exist."""
        if self.embedding_model is None:
            self._load_model()

        # Determine vector size from a dummy embedding
        try:
            dummy_vec = self.embedding_model.encode(["dummy"])[0]
            vector_size = len(dummy_vec)
        except Exception as exc:
            print("Error loading embedding model:", exc)
            vector_size = 1536
            return

        try:
            collections = self.client.get_collections().collections
            existing = set([c.name for c in collections])
        except Exception as e:
            # Handle older qdrant-client API or connection issues
            print(f"Warning: Could not check existing collections: {e}")
            existing = set()

        if self.collection_name not in existing:
            try:
                # Try newer API first
                self.client.recreate_collection(
                    collection_name=self.collection_name,
                    vectors_config=qmodels.VectorParams(
                        size=vector_size,
                        distance=qmodels.Distance.COSINE,
                    ),
                )
            except Exception as e:
                # Fallback for older API versions
                try:
                    self.client.create_collection(
                        collection_name=self.collection_name,
                        vector_size=vector_size,
                        distance=qmodels.Distance.COSINE,
                    )
                except Exception as e2:
                    print(f"Warning: Could not create collection: {e2}")
                    # Collection will be created on first use

    def add_documents(
        self,
        documents: List[str],
        meta_data: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Add documents to Qdrant."""
        if not documents:
            return
        if self.embedding_model is None:
            self._load_model()

        embeddings = self.embedding_model.encode(documents)

        payloads = []
        for idx, doc in enumerate(documents):
            payload = {"content": doc}  # type: Dict[str, Any]
            if meta_data and idx < len(meta_data) and meta_data[idx] is not None:
                payload.update(meta_data[idx])
            payloads.append(payload)

        points = []
        for i, vector in enumerate(embeddings):
            points.append(
                qmodels.PointStruct(
                    id=None,  # let Qdrant assign ID
                    vector=vector.tolist(),
                    payload=payloads[i],
                )
            )

        self.client.upsert(collection_name=self.collection_name, points=points)

    async def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve top-k relevant documents from Qdrant."""
        if not query.strip():
            return []
        if self.embedding_model is None:
            self._load_model()

        query_vector = self.embedding_model.encode([query])[0].tolist()

        try:
            search_result = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                with_payload=True,
            )
        except Exception as exc:
            print("Error querying Qdrant:", exc)
            return []

        results = []  # type: List[Dict[str, Any]]
        for point in search_result:
            payload = point.payload or {}
            results.append(
                {
                    "content": payload.get("content", ""),
                    "meta_data": payload,
                    "score": float(point.score) if point.score is not None else 0.0,
                    "id": point.id,
                }
            )

        return results
