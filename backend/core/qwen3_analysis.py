"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference
"""
from typing import List, Dict, Optional
import os
import json
from typing import Any, Dict
from core.sys_prompt import ANALYSIS_GENERATION_PROMPT
from core.qwen3_base import Qwen3BaseModel

class Qwen3AnalysisModel(Qwen3BaseModel):
    def __init__(self, model_path: Optional[str] = None):
        super().__init__(model_path)
        self.api_url = os.getenv("QWEN3_MATH_API_URL", "http://localhost:1234/v1/chat/completions")
        self.api_check_url = os.getenv("QWEN3_MATH_API_CHECK_URL", "http://localhost:1234/v1/chat/completions")

    async def solve(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await self.generate(messages, user_query, attachments)
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def generate(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=self.api_url,
                system_prompt=ANALYSIS_GENERATION_PROMPT,
                user_prompt=user_query,
                model=self.model_path,
                temperature=0.7,
                attachments=attachments
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)
        