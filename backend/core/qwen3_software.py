"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference
"""
from typing import List, Dict, Optional
import os
import json
from typing import Any, Dict
from core.sys_prompt import CODE_QUERY_CHECK_PROMPT
from core.sys_prompt import CODE_GENERATION_PROMPT
from core.sys_prompt import CODE_REVIEW_PROMPT
from core.qwen3_base import Qwen3BaseModel
from validators.routers import validate_code
from validators.comment_check import remove_comments
from validators.json_paser import safe_llm_json_parse

class Qwen3SoftwareModel(Qwen3BaseModel):
    def __init__(self):
        super().__init__()
        self.api_url = os.getenv("QWEN3_SOFTWARE_API_URL", "http://localhost:1235/v1/coder/generate")
        self.api_check_url = os.getenv("QWEN3_SOFTWARE_API_CHECK_URL", "http://localhost:1235/v1/coder/generate")
        
    async def handle_query(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:

        query_check_result = await self.check_query(messages, user_query, attachments)
        query_check_result = json.loads(query_check_result)
        if query_check_result.get('verdict') == "wrong":
            return "Please select appropriate model for your query."

        response = await self.generate(messages, user_query, attachments)
        if response == "<<<RAG_ENGINE>>>":
            return response

        print("Response: ", response)
        parse_result = safe_llm_json_parse(response)
        # validation_result = validate_code(json.loads(response))
        if not parse_result.get("ok"):
            print(f"JSON parsing error: {parse_result.get('error')}")
            print(f"Cleaned JSON: {parse_result.get('cleaned')}")
            return f"Error: Failed to parse model response as JSON. {parse_result.get('error')}"

        print("Parse result: ", parse_result)

        llm_response = parse_result.get("data")
        code = llm_response.get("code")[0]
        language = llm_response.get("language")
        if code == "<<<RAG_ENGINE>>>" or language == "English":
            return "<<<RAG_ENGINE>>>"

        validation_result = validate_code(parse_result.get("data"))

        if validation_result.get('error'):
            print(f"Error: {validation_result.get('error')}")

        if validation_result.get("valid"):
            try:
                cleaned = remove_comments(validation_result.get("code", ""), validation_result.get("language", ""))
                validation_result["code"] = cleaned
            except Exception as e:
                print("Comment removal failed:", e)
        else:
            # Validation failed; construct review request with error and code
            error_msg = validation_result.get("error", "Unknown validation error")
            invalid_code = validation_result.get("code", "")
            language = validation_result.get("language", "python")
            
            review_query = f"""The following {language} code failed validation with this error:
                            Error: {error_msg}

                            Invalid Code:
                            {invalid_code}

                            Please fix the code to resolve the validation error."""
            
            try:
                reviewed_response = await self.review(messages, review_query)
                review_parse_result = safe_llm_json_parse(reviewed_response)
                if not review_parse_result.get("ok"):
                    print(f"Review JSON parsing error: {review_parse_result.get('error')}")
                    print(f"Returning original code.")
                    return validation_result["code"]
                
                reviewed_response = review_parse_result.get("data")
                
                validation_result = validate_code(reviewed_response)

                if validation_result.get("valid"):
                    try:
                        cleaned = remove_comments(validation_result.get("code", ""), validation_result.get("language", ""))
                        validation_result["code"] = cleaned
                    except Exception as e:
                        print("Comment removal failed:", e)
                else:

                    validation_result["code"] = "sorry I am not able to help you with this issue."
                    print("Reviewed code is still invalid after review.")
            except Exception as e:
                print(f"Review failed: {e}. Returning original code.")

        return validation_result["code"]

    async def check_query(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await super().call_qwen_api(
                api_url=self.api_url,
                system_prompt=CODE_QUERY_CHECK_PROMPT,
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

        if not self.model or not self.tokenizer:

            try:
                result = await super().call_qwen_api(
                    api_url=self.api_url,
                    system_prompt=CODE_GENERATION_PROMPT,
                    user_prompt=user_query,
                    model=self.model_path,
                    temperature=0.7,
                    attachments=attachments
                )
                print(f"Result: {result}")
                return result
            except Exception as e:
                print("Error:", str(e))
                return "I apologize, but I encountered an error: " + str(e)
        
        # try:
        #     import asyncio
            
        #     # Format messages for Qwen3
        #     formatted_text = self._format_messages(messages, user_query)
            
        #     # Tokenize
        #     inputs = self.tokenizer(
        #         formatted_text,
        #         return_tensors="pt",
        #         padding=True,
        #         truncation=True,
        #         max_length=2048
        #     ).to(self.device)
            
        #     # Generate in executor to avoid blocking
        #     def _generate():
        #         with torch.no_grad():
        #             outputs = self.model.generate(
        #                 **inputs,
        #                 max_new_tokens=512,
        #                 temperature=0.7,
        #                 top_p=0.9,
        #                 do_sample=True,
        #                 pad_token_id=self.tokenizer.eos_token_id if self.tokenizer.eos_token_id else self.tokenizer.pad_token_id
        #             )
        #         return outputs
            
        #     loop = asyncio.get_event_loop()
        #     outputs = await loop.run_in_executor(None, _generate)
            
        #     # Decode response
        #     response = self.tokenizer.decode(
        #         outputs[0][inputs['input_ids'].shape[1]:],
        #         skip_special_tokens=True
        #     )
            
        #     return response.strip()
        # except Exception as e:
        #     print(f"Error generating response: {e}")
        #     return f"I apologize, but I encountered an error: {str(e)}"

    async def review(self, messages: List[Dict[str, str]], user_query: str) -> str:

        if not self.model or not self.tokenizer:

            try:
                result = await super().call_qwen_api(
                    api_url=self.api_url,
                    system_prompt=CODE_REVIEW_PROMPT,
                    user_prompt=user_query,
                    model=self.model_path,
                    temperature=0.7
                )
                print(f"Resultsssss: {result}")
                return result
            except Exception as e:
                print("Error:", str(e))
                return "I apologize, but I encountered an error: " + str(e)