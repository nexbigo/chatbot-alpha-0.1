"""
LLM Router - Routes requests to appropriate LLM based on model selection
"""
from typing import Dict, Any, Optional, List
from core.rag import RAGEngine
from core.qwen3_software import Qwen3SoftwareModel
from core.qwen3_math import Qwen3MathModel
from core.qwen3_analysis import Qwen3AnalysisModel
from core.qwen3_medical import Qwen3MedicalModel
import os
import json

try:
    from rag import RAGEngine
except ImportError:
    from core.rag import RAGEngine


class LLMRouter:
    """
    Routes chat requests to appropriate LLM handler
    Supports: Local Qwen3, RAG-enabled models, API-based models
    """
    
    def __init__(self):
        self.rag_engine = RAGEngine()
        self.qwen3_software = Qwen3SoftwareModel()
        self.qwen3_math = Qwen3MathModel()
        self.qwen3_analysis = Qwen3AnalysisModel()
        self.qwen3_medical = Qwen3MedicalModel()
    
    async def generate_response(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        session_id: str,
        user_query: str,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Route to appropriate LLM based on model_id.
        If attachments are provided, user_query is extended with attachment metadata
        and with extracted_attachment_text (from multimodal processing) when present.
        """
        effective_query = (user_query or "").strip()
        if attachments:
            parts = [f"{a.get('filename', 'file')} ({a.get('content_type', 'unknown')})" for a in attachments]
            effective_query = effective_query + "\n\n[User attached: " + ", ".join(parts) + "]"
        try:
            if model_id == "qwen3-software":
                if attachments:
                    effective_query = await self._handle_qwen3_analysis(messages, effective_query, attachments)
                    return await self._handle_qwen3_software(messages, effective_query.get("content"))
                return await self._handle_qwen3_software(messages, effective_query)

            if model_id == "qwen3-math":
                if attachments:
                    effective_query = await self._handle_qwen3_analysis(messages, effective_query, attachments)
                    return await self._handle_qwen3_math(messages, effective_query.get("content"))
                return await self._handle_qwen3_math(messages, effective_query)

            elif model_id == "qwen3-rag":
                if attachments:
                    effective_query = await self._handle_qwen3_analysis(messages, effective_query, attachments)
                    return await self._handle_qwen3_rag(messages, effective_query.get("content"))
                return await self._handle_qwen3_rag(messages, effective_query)

            elif model_id == "qwen3-analysis":
                return await self._handle_qwen3_analysis(messages, effective_query, attachments)

            elif model_id == "qwen3-medical":
                response = None
                if attachments:
                    effective_query = await self._handle_qwen3_analysis(messages, effective_query, attachments)
                    response = await self._handle_qwen3_medical(messages, effective_query.get("content"))
                else:
                    response = await self._handle_qwen3_medical(messages, effective_query)

                print("response ==== >", response)
                return await self._handle_qwen3_rag(messages, json.dumps(response))

            elif model_id == "qwen3-choice":
                if attachments:
                    effective_query = await self._handle_qwen3_analysis(messages, effective_query, attachments)
                    return await self._handle_qwen3_choice(messages, effective_query.get("content"))
                return await self._handle_qwen3_choice(messages, effective_query)

            else:
                return await self._handle_general_filter(model_id, messages, effective_query, session_id)
        
        except Exception as e:
            return {
                "content": f"Error generating response: {str(e)}",
                "error": str(e),
                "model": model_id
            }
    
    async def _handle_qwen3_software(self, messages: List[Dict], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Handle Qwen3 software model"""

        response = await self.qwen3_software.handle_query(messages, user_query, attachments)
        if response == "<<<RAG_ENGINE>>>":
            # we should add retry the generation later
            # user originally asked for concepts, explanations, or any other non-code related questions
            rag_response = await self._handle_qwen3_rag(messages, user_query, attachments)
            return rag_response
        
        return {
            "content": response,
            "model": "qwen3-software",
            "source": "local"
        }
    async def _handle_qwen3_math(self, messages: List[Dict], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Handle Qwen3 software model"""

        response = await self.qwen3_math.solve(messages, user_query, attachments)
        print("response", response)
        if response == "<<<RAG_ENGINE>>>":
            # we should add retry the generation later
            # user originally asked for concepts, explanations, or any other non-code related questions
            rag_response = await self._handle_qwen3_rag(messages, user_query, attachments)
            return rag_response
        
        print("returning response", response)
        return {
            "content": response,
            "model": "qwen3-math",
            "source": "local"
        }

    async def _handle_qwen3_rag(self, messages: List[Dict], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Handle Qwen3 with RAG using your PDF Ask & Answer backend (/ask API)."""
        # Retrieve relevant chunks from your PDF server (same Qdrant + embeddings as your app)
        
        rag_context = await self.rag_engine.retrieve(user_query, top_k=5)
        
        # Enhance messages with RAG context for the LLM
        enhanced_messages = messages.copy()
        if rag_context:
            context_text = "\n\nRelevant context from your documents:\n" + "\n".join(
                [ctx.get("content", "") for ctx in rag_context if ctx.get("content")]
            )
            if context_text.strip():
                enhanced_messages.append({
                    "role": "system",
                    "content": context_text
                })
        
        # Generate answer with Qwen3 using the retrieved context
        # response = await self.qwen3_software.generate(enhanced_messages, user_query)
        
        rag_json_str = json.dumps(rag_context, ensure_ascii=False)

        return {
            "content": rag_json_str,
            "model": "qwen3-rag",
            "source": "local",
        }
    
    async def _handle_qwen3_analysis(self, messages: List[Dict], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        response = await self.qwen3_analysis.solve(messages, user_query, attachments)
        return {
            "content": response,
            "model": "qwen3-analysis",
            "source": "local"
        }
        
    async def _handle_qwen3_medical(self, messages: List[Dict], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Handle Qwen3 medical model"""

        response = await self.qwen3_medical.solve(messages, user_query, attachments)
        # if response == "<<<RAG_ENGINE>>>":
        #     # we should add retry the generation later
        #     # user originally asked for concepts, explanations, or any other non-code related questions
        #     rag_response = await self._handle_qwen3_rag(messages, user_query, attachments)
        #     return rag_response
        
        return response
        # return {
        #     "content": response,
        #     "model": "qwen3-medical",
        #     "source": "local"
        # }

    async def _handle_qwen3_choice(self, messages: List[Dict], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Handle Qwen3 choice model"""
        pass

    async def _handle_general_filter(
        self,
        model_id: str,
        messages: List[Dict],
        user_query: str,
        session_id: str
    ) -> Dict[str, Any]:
        """
        General filter logic built on top of RAG layer
        Can apply custom filtering, post-processing, etc.
        """
        # Retrieve from RAG
        rag_context = await self.rag_engine.retrieve(user_query, top_k=5)
        
        # Apply custom filter logic (e.g., relevance scoring, content filtering)
        filtered_context = self._apply_filters(rag_context, user_query)
        
        # Use Qwen3 local as default backend
        enhanced_messages = messages.copy()
        if filtered_context:
            context_text = "\n\nFiltered context:\n" + "\n".join([ctx["content"] for ctx in filtered_context])
            enhanced_messages.append({
                "role": "system",
                "content": context_text
            })
        
        response = await self.qwen3_software.generate(enhanced_messages, user_query)
        
        return {
            "content": response,
            "model": model_id,
            "source": "general-filter",
            "filtered_context": filtered_context
        }
    
    def _apply_filters(self, context: List[Dict], query: str) -> List[Dict]:
        """Apply custom filtering logic to RAG results"""
        # Example: Filter by relevance score, length, etc.
        filtered = []
        for ctx in context:
            # Simple relevance check (can be enhanced)
            if ctx.get("score", 0) > 0.3:  # Threshold
                filtered.append(ctx)
        return filtered[:3]  # Return top 3 filtered results
