"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference
"""
from typing import List, Dict, Optional
import os
import json
from typing import Any, Dict
from core.sys_prompt import MATH_QUERY_CHECK_PROMPT
from core.sys_prompt import MATH_GENERATION_PROMPT
from core.qwen3_base import Qwen3BaseModel
import re

class Qwen3MathModel(Qwen3BaseModel):
    def __init__(self, model_path: Optional[str] = None):
        super().__init__(model_path)
        self.api_url = os.getenv("QWEN3_MATH_API_URL", "http://localhost:1234/v1/chat/completions")
        self.api_check_url = os.getenv("QWEN3_MATH_API_CHECK_URL", "http://localhost:1234/v1/chat/completions")

    async def solve(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None):
        try:
            query_check_result = await self.check_query(messages, user_query, attachments)
            query_check_result = json.loads(query_check_result)
            if query_check_result.get('verdict') == "wrong":
                return "Please select appropriate model for your query."
            
            result = await self.generate(messages, user_query, attachments)
<<<<<<< HEAD
            print("result", result)
            mathematical_result = await self.extract_math(result)
            print("mathematical_result", mathematical_result)
            dollor_removed = await self.remove_dollar_signs(mathematical_result)
            print("dollor_removed", dollor_removed)
            return dollor_removed
=======
            if result == "<<<RAG_ENGINE>>>":
                return result
            parsed_result = await self.parse_result(result)
            
            problem = await self.extract_math(parsed_result["problem"])
            step_arr = []
            final_result = []
            for value in parsed_result["steps"]:
                item = await self.extract_math(value["formula"])
                formatted_step = await self.remove_dollar_signs(item)
                step_arr.append(formatted_step)

            for value in parsed_result["final"]:
                item = await self.extract_math(value["formula"])
                formatted_step = await self.remove_dollar_signs(item)
                final_result.append(item)

            return {
                "problem" : problem,
                "steps": step_arr,
                "final": final_result
            }
>>>>>>> bc23317ea7878d0bf4809c6dd1afc476a7f237ef
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def check_query(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=self.api_url,
                system_prompt=MATH_QUERY_CHECK_PROMPT,
                user_prompt=user_query,
                model=self.model_path,
                temperature=0.7,
                attachments=attachments
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def generate(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=self.api_url,
                system_prompt=MATH_GENERATION_PROMPT,
                user_prompt=user_query,
                model=self.model_path,
                temperature=0.7,
                attachments=attachments
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)
        
    async def extract_math(self, text: str):
        matches = re.findall(r'\$[^$]*\$', text)
        return ' '.join(matches)
    
    async def remove_dollar_signs(self, text: str):
        result = text.replace('$', '')
        return result
    
    async def parse_result(self, text: str):
        parsed = json.loads(text)
        
        result = {
            "problem" : parsed["problem"],
            "steps": parsed["steps"],
            "final": parsed["final"]
        }
        return result