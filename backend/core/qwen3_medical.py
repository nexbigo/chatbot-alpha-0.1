"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference
"""
from typing import List, Dict, Optional
import os
import json
from typing import Any, Dict
from core.sys_prompt import MEDICAL_QUERY_CHECK_PROMPT
from core.sys_prompt import MEDICAL_GENERATION_PROMPT
from core.sys_prompt import MEDICAL_GENERATION_PROMPT_V1
from core.qwen3_base import Qwen3BaseModel
import re

class Qwen3MedicalModel(Qwen3BaseModel):
    def __init__(self, model_path: Optional[str] = None):
        super().__init__(model_path)
        self.model_path = 'Qwen2.5-7B-Instruct-1M'
        self.api_url = os.getenv("QWEN3_MEDICAL_API_URL", "http://localhost:1235/v1/instruct/generate")

    async def solve(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None):
        try:
            query_check_result = await self.check_query(messages, user_query, attachments)
            query_check_result = json.loads(query_check_result)
            if query_check_result.get('verdict') == "wrong":
                return "Please select appropriate model for your query."
            
            result = await self.generate(messages, user_query, attachments)
            if result == "<<<RAG_ENGINE>>>":
                return result
            return result
            
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def check_query(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=self.api_url,
                system_prompt=MEDICAL_QUERY_CHECK_PROMPT,
                user_prompt=user_query,
                model=self.model_path,
                temperature=0.7,
                attachments=attachments
            )
            result = await self.remove_think_tags(result)
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def generate(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=self.api_url,
                system_prompt=MEDICAL_GENERATION_PROMPT,
                user_prompt=user_query,
                model=self.model_path,
                temperature=0.7,
                attachments=attachments
            )
            result = await self.remove_think_tags(result)
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)
        
    async def remove_think_tags(self, text):
        # Use regular expression to remove everything between <think></think> tags
        cleaned_text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        cleaned_text = cleaned_text.replace('<|im_end|>', '')
        return cleaned_text