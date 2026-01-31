"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference
"""
from typing import List, Dict, Optional
import os
import json
from typing import Any, Dict
from core.sys_prompt import CODE_GENERATION_PROMPT
from core.sys_prompt import CODE_REVIEW_PROMPT
from core.qwen3_base import Qwen3BaseModel
from validators.routers import validate_code

class Qwen3SoftwareModel(Qwen3BaseModel):
    def __init__(self):
        super().__init__()
        self.api_url = os.getenv("QWEN3_SOFTWARE_API_URL", "http://localhost:1234/v1/chat/completions")
        self.api_check_url = os.getenv("QWEN3_SOFTWARE_API_CHECK_URL", "http://localhost:1234/v1/chat/completions")
        
    async def handle_query(self, messages: List[Dict[str, str]], user_query: str) -> str:

        response = await self.generate(messages, user_query)

        print("-------------------------Response---------------------------")
        print(response)
        if response == "<<<RAG_ENGINE>>>":
            # call rag engine to generate response
            # rag_response = await self.rag_engine.generate(user_query)
            # return {
            #     "content": "<<<RAG_ENGINE>>>",
            #     "model": "qwen3-software",
            #     "source": "local"
            # }
            return response

        filtered_response = await self.review(user_query, response)

        print("-------------------------Filtered Response---------------------------")
        print(filtered_response)
        # return filtered_response
        
        # if filtered_response == "<<<RAG_ENGINE>>>":
        #     # we should add retry the generation later
        #     # user originally asked for concepts, explanations, or any other non-code related questions
        #     return {
        #         "content": "<<<LLM_A_GENERATION_ERROR>>>",
        #         "model": "qwen3-software",
        #         "source": "local"
        #     }

        # if filtered_response == "<<<UNEXPECTED_RESPONSE>>>":
        #     # we should add retry the generation later
        #     # user originally asked for code generation or code updates but the generated response is not a code else than "<<<RAG_ENGINE>>>"
        #     return {
        #         "content": "<<<UNEXPECTED_RESPONSE>>>",
        #         "model": "qwen3-software",
        #         "source": "local"
        #     }

        # if filtered_response == "<<<UNEXPECTED_RAG_ENGINE>>>":
        #     # we should add retry the generation later
        #     # user originally asked for code generation or code updates but the generated response is "<<<RAG_ENGINE>>>"
        #     return {
        #         "content": "<<<UNEXPECTED_RAG_ENGINE>>>",
        #         "model": "qwen3-software",
        #         "source": "local"
        #     }

        # return {
        #     "content": filtered_response,
        #     "model": "qwen3-software",
        #     "source": "local"
        # }

        # Validate generated code
        
        # testcode = {"language": "python", "code": "print('Hello, World!')"}
        testcode = {"language": "javascript", "code": "console.log('Hello, World!');"}
        validation_result = validate_code(testcode)
        print("\n--- Code Validation Result ---")
        print(f"Valid: {validation_result}")
        if validation_result.get('error'):
            print(f"Error: {validation_result.get('error')}")
        print("----------------------------------------\n")

        # If validation fails, regenerate once
        if not validation_result.get("valid"):
            filtered_response = await self.generate(messages, user_query)
            filtered_response = await self.review(user_query, filtered_response)
            validation_result = validate_code({"language": "python", "code": filtered_response})

        return {
            "content": filtered_response,
            "model": "qwen3-software",
            "source": "local",
            "code_validation": validation_result
        }

    async def generate(self, messages: List[Dict[str, str]], user_query: str) -> str:

        if not self.model or not self.tokenizer:

            # Fallback mock response
            # return self._mock_response(user_query)
            try:
                result = await super().call_qwen_api(
                    api_url=self.api_url,
                    system_prompt=CODE_GENERATION_PROMPT,
                    user_prompt=user_query,
                    model=self.model_path,
                    temperature=0.7
                )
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
          
    async def review(self, user_query: str, response: str) -> str:
        try:
            reviewPrompt = f"""Original user query(question): {user_query}
                            Generated code or output to review: {response}"""

            print("-------------------------Review Prompt---------------------------")
            print(reviewPrompt)
            result = await super().call_qwen_api(
                api_url=self.api_check_url,
                system_prompt=CODE_REVIEW_PROMPT,
                user_prompt=reviewPrompt,
                model=self.model_path,
                temperature=0.7
            )
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

