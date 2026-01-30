"""
LLM Router - Routes requests to appropriate LLM based on model selection
"""
from typing import Dict, Any, Optional, List
from core.rag import RAGEngine
from core.qwen3_software import Qwen3SoftwareModel
from core.qwen3_math import Qwen3MathModel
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
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
    
    async def generate_response(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        session_id: str,
        user_query: str
    ) -> Dict[str, Any]:
        """
        Route to appropriate LLM based on model_id
        
        Args:
            model_id: Selected model identifier
            messages: Conversation history
            session_id: Current session ID
            user_query: Current user query
            
        Returns:
            Response dictionary with content and metadata
        """
        try:
            # Route based on model type
            if model_id == "qwen3-software":
                return await self._handle_qwen3_software(messages, user_query)

            if model_id == "qwen3-math":
                return await self._handle_qwen3_math(messages, user_query)

            elif model_id == "qwen3-rag":
                return await self._handle_qwen3_rag(messages, user_query)
            
            elif model_id.startswith("openai-"):
                return await self._handle_openai(model_id, messages, user_query)
            
            else:
                # Default to general filter logic
                return await self._handle_general_filter(model_id, messages, user_query, session_id)
        
        except Exception as e:
            return {
                "content": f"Error generating response: {str(e)}",
                "error": str(e),
                "model": model_id
            }
    
    async def _handle_qwen3_software(self, messages: List[Dict], user_query: str) -> Dict[str, Any]:
        """Handle Qwen3 software model"""
        response = await self.qwen3_software.handle_query(messages, user_query)

        if response == "<<<RAG_ENGINE>>>":
            # we should add retry the generation later
            # user originally asked for concepts, explanations, or any other non-code related questions
            rag_response = await self._handle_qwen3_rag(messages, user_query)
            return rag_resposne
        
        if response == "<<<UNEXPECTED_RESPONSE>>>":
            # we should add retry the generation later
            # user originally asked for code generation or code updates but the generated response is not a code else than "<<<RAG_ENGINE>>>"
            return {
                "content": "<<<UNEXPECTED_RESPONSE>>>",
                "model": "qwen3-software",
                "source": "local"
            }

        if response == "<<<UNEXPECTED_RAG_ENGINE>>>":
            # we should add retry the generation later
            # user originally asked for code generation or code updates but the generated response is "<<<RAG_ENGINE>>>"
            return {
                "content": "<<<UNEXPECTED_RAG_ENGINE>>>",
                "model": "qwen3-software",
                "source": "local"
            }

        return {
            "content": response,
            "model": "qwen3-software",
            "source": "local"
        }
    async def _handle_qwen3_math(self, messages: List[Dict], user_query: str) -> Dict[str, Any]:
        """Handle Qwen3 software model"""
        
        MAX_RETRY = 5
        count_retries = 0
        check_result = "none"

        while (check_result != "correct") :
            response = await self.qwen3_math.generate(messages, user_query)
            print("----------"+ response + "-----------")
            filtered_response = await self.qwen3_math.review(user_query, response)
            parsed_check_result = json.loads(filtered_response)
            check_result = parsed_check_result["verdict"].casefold()
            print("----------"+ check_result + "-----------")
            
            count_retries += 1
            if count_retries == MAX_RETRY:
                break

            if check_result == "correct":
                return {
                    "content": response,
                    "model": "qwen3-math",
                    "source": "local"
                }

        return {
            "content": "Sorry, we can't solve this problem!!!",
            "model": "qwen3-math",
            "source": "local"
        }

    async def _handle_qwen3_rag(self, messages: List[Dict], user_query: str) -> Dict[str, Any]:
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
        response = await self.qwen3_software.generate(enhanced_messages, user_query)
        
        print("-------------------------RAG Context---------------------------")
        print(rag_context)

        return {
            "content": response,
            "model": "qwen3-rag",
            "source": "local",
            "rag_context": rag_context
        }
    
    async def _handle_openai(self, model_id: str, messages: List[Dict], user_query: str) -> Dict[str, Any]:
        """Handle OpenAI API models"""
        try:
            from openai import OpenAI
            import asyncio
            
            if not self.openai_api_key:
                return {
                    "content": "OpenAI API key not configured. Please set OPENAI_API_KEY environment variable.",
                    "error": "API key missing",
                    "model": model_id
                }
            
            # Initialize OpenAI client
            client = OpenAI(api_key=self.openai_api_key)
            
            # Map model IDs to OpenAI model names
            model_map = {
                "openai-gpt4": "gpt-4",
                "openai-gpt3.5": "gpt-3.5-turbo"
            }
            
            openai_model = model_map.get(model_id, "gpt-3.5-turbo")
            
            # Format messages for OpenAI
            formatted_messages = [
                {"role": msg["role"], "content": msg["content"]}
                for msg in messages
            ]
            formatted_messages.append({"role": "user", "content": user_query})
            
            # Run OpenAI call in executor to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: client.chat.completions.create(
                    model=openai_model,
                    messages=formatted_messages
                )
            )
            
            return {
                "content": response.choices[0].message.content,
                "model": model_id,
                "source": "openai-api"
            }
        except Exception as e:
            return {
                "content": f"OpenAI API error: {str(e)}",
                "error": str(e),
                "model": model_id
            }
    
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
