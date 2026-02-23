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
        # self.model_path = "Qwen2.5-Omni-3B"

    async def solve(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            analysis_result = ""
            if attachments:
                for attachment in attachments:
                    if attachment['content_type'].startswith('image'):
                        api_url = os.getenv("QWEN3_ANALYSIS_API_URL_VL", "http://localhost:1235/v1/vision/generate")
                        result = await self.generate(messages, user_query, api_url, "Qwen3-4B-Vision", [attachment])
                        analysis_result += result
                    elif attachment['content_type'].startswith('audio'):
                        api_url = os.getenv("QWEN3_ANALYSIS_API_URL_AUDIO", "http://localhost:1235/v1/omni/generate")
                        result = await self.generate(messages, user_query, api_url, "Qwen2.5-Omni-3B", [attachment])
                        analysis_result += result
                    analysis_result += '\n'
            # result = await self.generate(messages, user_query, attachments)
            analysis_result += f"{user_query}"

            return analysis_result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def generate(self, messages: List[Dict[str, str]], user_query: str, api_url: str, model_name: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=api_url,
                system_prompt=ANALYSIS_GENERATION_PROMPT,
                user_prompt=user_query,
                model=model_name,
                temperature=0.7,
                attachments=attachments
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)
        