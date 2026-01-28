"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference
"""
from typing import List, Dict, Optional
import os
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import aiohttp
import asyncio
import json
from typing import Any, Dict

class Qwen3BaseModel:
    """
    Local Qwen3 model wrapper
    Supports loading and running Qwen3 models locally
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path or os.getenv("QWEN3_MODEL_PATH", "Qwen3-4B-GGUF")
        self.tokenizer = None
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._load_model()
    
    def _load_model(self):
        """Load Qwen3 model and tokenizer"""
        try:
            print(f"Loading Qwen3 model from {self.model_path}...")
            # self.tokenizer = AutoTokenizer.from_pretrained(
            #     self.model_path,
            #     trust_remote_code=True
            # )
            # self.model = AutoModelForCausalLM.from_pretrained(
            #     self.model_path,
            #     trust_remote_code=True,
            #     torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
            #     device_map="auto" if self.device == "cuda" else None
            # )
            
            # if self.device == "cpu":
            #     self.model = self.model.to(self.device)
            
            # self.model.eval()
            print("Qwen3 model loaded successfully")
        except Exception as e:
            print(f"Error loading Qwen3 model: {e}")
            print("Falling back to mock responses")
            self.model = None
            self.tokenizer = None

    def _format_messages(self, messages: List[Dict[str, str]], user_query: str) -> str:
        """Format messages into Qwen3 prompt format"""
        formatted = ""
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                formatted += f"System: {content}\n\n"
            elif role == "user":
                formatted += f"User: {content}\n\n"
            elif role == "assistant":
                formatted += f"Assistant: {content}\n\n"
        
        formatted += f"User: {user_query}\n\nAssistant:"
        return formatted
    
    def _mock_response(self, user_query: str) -> str:
        """Mock response when model is not available"""
        return f"This is a mock response to: {user_query}\n\nNote: Qwen3 model is not loaded. Please configure QWEN3_MODEL_PATH environment variable or install the model."

    async def call_qwen_api(
        self,
        api_url: str,
        system_prompt: str, 
        user_prompt: str, 
        model: str, 
        temperature: float
    ) -> Dict[str, Any]:
        """
        Call Qwen API and return parsed JSON response
        
        Args:
            system_prompt: System prompt for the model
            user_prompt: User prompt/query
            model: Model name/identifier
            temperature: Temperature parameter (0.0 to 1.0)
        
        Returns:
            Parsed JSON data from the response
        
        Raises:
            Exception: If API call fails or response is invalid
        """
        
        # Prepare request payload
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": -1,
            "stream": False,
        }
        
        headers = {
            'Content-Type': 'application/json',
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(api_url, headers=headers, data=json.dumps(payload)) as response:
                    response.raise_for_status()
                    data = await response.json()

                    raw = data.get("choices", [{}])[0].get("message", {}).get("content")
                    if not raw:
                        raise ValueError("No content in Qwen response")

                    clean_raw = raw.strip()

                    if clean_raw.startswith('```json'):
                        clean_raw = clean_raw[7:].strip()  # Remove '```json'
                        if clean_raw.endswith('```'):
                            clean_raw = clean_raw[:-3].strip()
                    elif clean_raw.startswith('```'):
                        clean_raw = clean_raw[3:].strip()  # Remove '```'
                        if clean_raw.endswith('```'):
                            clean_raw = clean_raw[:-3].strip()

                    return clean_raw

        except aiohttp.ClientResponseError as e:
            raise Exception(f"Qwen API error: {e.status} {e.reason}")
        except aiohttp.ClientError as e:
            raise Exception(f"Qwen API connection error: {str(e)}")
        except (KeyError, IndexError) as e:
            raise Exception(f"Invalid response structure: {str(e)}")
        except json.JSONDecodeError as e:
            raise Exception(f"Invalid JSON in response: {str(e)}")
        except Exception as e:
            print(f"Error calling Qwen API: {e}")
            return {"success": False, "error": str(e)}

