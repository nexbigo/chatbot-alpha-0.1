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

from validators.math_json_sanitizer import parse_math_json_safe
from validators.math_unit_detecting import get_expressions


class Qwen3MathModel(Qwen3BaseModel):
    def __init__(self, model_path: Optional[str] = None):
        super().__init__(model_path)
        self.model_path = 'Qwen3-4B-MATH-MARL-structure'
        self.api_url = os.getenv("QWEN3_MATH_API_URL", "http://localhost:1235/v1/math/generate")

    async def solve(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None):
        try:
            query_check_result = await self.check_query(
                messages,
                user_query,
                attachments
            )
            query_check_result = json.loads(query_check_result)
            if query_check_result.get('verdict') == "wrong":
                return "Please select appropriate model for your query."
            
            result = await self.generate(messages, user_query, attachments)
            if "<<<RAG_ENGINE>>>" in result:
                return "<<<RAG_ENGINE>>>"
            print("result", result)
            parsed_result = await self.parse_result(result)
            print("parsed_result", parsed_result)
            # maths_problem = await self.extract_math(parsed_result["problem"])
            # problem = await self.remove_dollar_signs(maths_problem)
            step_arr = []
            # final_result = []
            final_math = await self.get_expression(parsed_result["final"], "final")
            final_result = await self.remove_dollar_signs(final_math)
            for value in parsed_result["steps"]:
                # item = await self.extract_math(value["formula"])
                if(value["formula"]):
                    item = await self.get_expression(value["formula"], "step")
                else:
                    item = await self.get_expression(value["text"], "step")
                formatted_step = await self.remove_dollar_signs(item)
                step_arr.append(formatted_step)
            print("step_arr", step_arr)
            if final_result == "":
                final_result = step_arr[len(step_arr) - 1]
            # for value in parsed_result["final"]:
            #     item = await self.extract_math(value)
            #     formatted_step = await self.remove_dollar_signs(item)
            #     final_result.append(formatted_step)
            print("final_result", final_result)
            return json.dumps({
                # "problem" : problem,
                "steps": step_arr,
                "final": final_result
            })
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error1: " + str(e)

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
            print("cleaning ......... ")
            result = await self.remove_think_tags(result)
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error2: " + str(e)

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
            result = await self.remove_think_tags(result)
            result = await self.remove_text_wrapper(result)
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error3: " + str(e)
        
    async def extract_math(self, text: str):
        # Find all matches with text between $ symbols
        matches = re.findall(r'\$([^$]+)\$', text)
        
        # Filter out any matches that are only a single character
        filtered_matches = [match for match in matches if len(match) > 1]
        
        # Return the filtered matches joined by a space
        # return ' '.join(f'${match}$' for match in filtered_matches)
        return text
    
    async def remove_dollar_signs(self, text: str):
        result = text.replace('$', '')
        return result
    
    async def parse_result(self, text: str):
        parsed = parse_math_json_safe(text)
        result = {
            # "problem": parsed["problem"],
            "steps": parsed["steps"],
            "final": parsed["final"]
        }
        return result

    async def remove_think_tags(self, text):
        # Use regular expression to remove everything between <think></think> tags
        cleaned_text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        cleaned_text = cleaned_text.replace('<|im_end|>', '')
        return cleaned_text
    
    async def get_expression(self, text: str, type: str):
        print(text, "detecting math")
        detected_expressions = get_expressions(text, type)
        expressions = []
        for value in detected_expressions:
            if(value["unit"]):
                item = str(value["expr"]) + str(value["unit"])
            else:
                item = value["expr"]
            if(item):
                expressions.append(item)
        # expressions are string array now
        result = ','.join(expressions)
        print(result, "detected math")
        return result
    
    async def remove_text_wrapper(self, s):
        result = []
        i = 0
        n = len(s)

        while i < n:
            if s.startswith('\\\\text{', i):  # match \\text{
                i += 7  # skip "\\text{"
                brace_count = 1
                start = i

                while i < n and brace_count > 0:
                    if s[i] == '{':
                        brace_count += 1
                    elif s[i] == '}':
                        brace_count -= 1
                    i += 1

                # append inner content (exclude closing brace)
                result.append(s[start:i-1])
            else:
                result.append(s[i])
                i += 1

        return ''.join(result)
    
    async def remove_backslash_comma(self, text: str):
        if text is None:
            return ""
        else:
            filtered4 = text.replace("////,", "")
            return filtered4.replace("//,", "")