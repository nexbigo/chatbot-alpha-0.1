"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference
"""
from typing import List, Dict, Optional
import os
import json
from typing import Any, Dict
from core.sys_prompt import MATH_GENERATION_PROMPT
from core.sys_prompt import MATH_REVIEW_PROMPT
from core.sys_prompt import FILTER_RESPONSE_PROMPT
from core.qwen3_base import Qwen3BaseModel

class Qwen3MathModel(Qwen3BaseModel):
    def __init__(self, model_path: Optional[str] = None):
        super().__init__(model_path)
        self.api_url = os.getenv("QWEN3_MATH_API_URL", "http://localhost:1234/v1/chat/completions")
        self.api_check_url = os.getenv("QWEN3_MATH_API_CHECK_URL", "http://localhost:1234/v1/chat/completions")

    async def generate(self, messages: List[Dict[str, str]], user_query: str) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=self.api_url,
                system_prompt=MATH_GENERATION_PROMPT,
                user_prompt=user_query,
                model=self.model_path,
                temperature=0.3
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def review(self, user_query: str, response: str) -> str:
        try:
            reviewPrompt = f"This is a problem {user_query}. Final answer is {response}. Please review this if the answer is correct for the problem."
            result = await super().call_qwen_api(
                api_url=self.api_check_url,
                system_prompt=MATH_REVIEW_PROMPT,
                user_prompt=reviewPrompt,
                model=self.model_path,
                temperature=0.1
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)
        
    async def filter_response(self, user_query: str, response: str) -> str:
        try:
            filterPrompt = f"This is a problem {user_query}. The generated answer is {response}."
            result = await super().call_qwen_api(
                api_url=self.api_check_url,
                system_prompt=FILTER_RESPONSE_PROMPT,
                user_prompt=filterPrompt,
                model=self.model_path,
                temperature=0.1
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

    async def solve(self, messages: List[Dict[str, str]], user_query: str) -> str:
        try:
            result = await self.generate(messages, user_query)
            return result            
            # filtered_response = await self.filter_response(user_query, result)
            # print("-------------------------Filtered Response---------------------------")
            # print(filtered_response)

            # parsed_filtered_response = json.loads(filtered_response)
            # filtered_response_verdict = parsed_filtered_response["verdict"].casefold()
            # if(filtered_response_verdict == "correct"):
            #     return result
            # else:
            #     # return await self.solve(messages, user_query)
            #     return "response include unallowed content"
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

