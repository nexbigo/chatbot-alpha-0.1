"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference.
Supports text-only and multimodal (image/audio/video/document) user prompts via call_qwen_api.
"""
from typing import List, Dict, Optional, Any
import os
import base64
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import aiohttp
import asyncio
import json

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

    @staticmethod
    def _attachment_to_content_part(att: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Build one content part for an attachment (image/audio/video/document).
        Reads file from path and returns OpenAI-style multimodal part (image_url with data URL).
        """
        path = att.get("path")
        content_type = (att.get("content_type") or "").strip().lower() or "application/octet-stream"
        if not path or not os.path.isfile(path):
            return None
        try:
            with open(path, "rb") as f:
                raw = f.read()
            b64 = base64.standard_b64encode(raw).decode("ascii")
            data_url = f"data:{content_type};base64,{b64}"
        except Exception:
            return None
        if content_type.startswith("image/"):
            return {"type": "image", "image": data_url}
        return {"type": "image", "image": data_url}

    @staticmethod
    def _attachment_to_content_part_for_omni(att: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Build one content part for an attachment (image/audio/video/document).
        Reads file from path and returns OpenAI-style multimodal part (image_url with data URL).
        """
        path = att.get("path")
        content_type = (att.get("content_type") or "").strip().lower() or "application/octet-stream"

        print(f"Content type: {content_type}")
        print(f"Path: {path}")

        if not path or not os.path.isfile(path):
            return None
        try:
            with open(path, "rb") as f:
                raw = f.read()
            b64 = base64.standard_b64encode(raw).decode("ascii")
            data_url = f"data:{content_type};base64,{b64}"
        except Exception:
            return None
        if content_type.startswith("image/"):
            return {"type": "image", "image_url": data_url}
        if content_type.startswith("audio/"):
            return {"type": "audio", "audio_url": data_url}
        if content_type.startswith("video/"):
            return {"type": "video", "video": path}
        if content_type.startswith("document/"):
            return {"type": "document", "document_url": data_url}

    async def call_qwen_api(
        self,
        api_url: str,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Any:
        """
        Call Qwen API with optional multimodal attachments.
        Supports text-only (content as string) or text + image/audio/video/document (content as list of parts).

        Args:
            api_url: Chat completions endpoint URL
            system_prompt: System prompt for the model
            user_prompt: User prompt/query (text)
            model: Model name/identifier
            temperature: Temperature parameter (0.0 to 1.0)
            attachments: Optional list of dicts with "path", "content_type", "filename". Files are sent as base64 data URLs.

        Returns:
            Response content (string). For JSON-style responses, returned as raw string for caller to parse.
        """
        user_content: Any = []
        system_content: Any
        if attachments:
            if model == "Qwen2.5-Omni-3B":
                # content_parts = [{"type": "text", "text": (user_prompt or "").strip() or "(No text)"}]
                content_parts = []
                for att in attachments:
                    part = self._attachment_to_content_part_for_omni(att)
                    if part:
                        content_parts.append(part)
                user_content = content_parts
                system_content = [{
                    "type": "text",
                    "text": (system_prompt or "").strip() or "(No text)"
                }]
                user_content.append({
                    "type": "text",
                    "text": "Transcribe this audio to text."
                })
            elif model == "Qwen3-4B-Vision":
                # content_parts = [{"type": "text", "text": (user_prompt or "").strip() or "(No text)"}]
                content_parts = []
                for att in attachments:
                    part = self._attachment_to_content_part(att)
                    if part:
                        content_parts.append(part)
                user_content = content_parts
                system_content = [{
                    "type": "text",
                    "text": (system_prompt or "").strip() or "(No text)"
                }]
            else:
                # content_parts = [{"type": "text", "text": (user_prompt or "").strip() or "(No text)"}]
                content_parts = []
                for att in attachments:
                    part = self._attachment_to_content_part(att)
                    if part:
                        content_parts.append(part)
                user_content = content_parts
                system_content = [{
                    "type": "text",
                    "text": (system_prompt or "").strip() or "(No text)"
                }]

        else:
            if model == "Qwen2.5-Omni-3B":
                system_content = [{
                    "type": "text",
                    "text": (system_prompt or "").strip() or "(No text)"
                }]
                user_content.append({
                    "type": "text",
                    "text": (user_prompt or "").strip() or "(No text)"
                })
            elif model == "Qwen3-4B-Vision":
                system_content = [{
                    "type": "text",
                    "text": (system_prompt or "").strip() or "(No text)"
                }]
                user_content.append({
                    "type": "text",
                    "text": (user_prompt or "").strip() or "(No text)"
                })
            else:
                user_content = (user_prompt or "").strip()
                system_content = (system_prompt or "").strip()

        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content},
        ]
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": -1,
            "stream": False,
        }
        headers = {"Content-Type": "application/json"}

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None)) as session:
                async with session.post(api_url, headers=headers, data=json.dumps(payload)) as response:
                    response.raise_for_status()
                    data = await response.json()

            raw = data.get("choices", [{}])[0].get("message", {}).get("content")
            print(f"Qwen API raw: {raw}")

            if raw is None:
                raise ValueError("No content in Qwen response")
            if isinstance(raw, list):
                raw = " ".join(
                    p.get("text", "") for p in raw if isinstance(p, dict) and p.get("type") == "text"
                )
            clean_raw = (raw or "").strip()

            if clean_raw.startswith("```json"):
                clean_raw = clean_raw[7:].strip()
                if clean_raw.endswith("```"):
                    clean_raw = clean_raw[:-3].strip()
            elif clean_raw.startswith("```"):
                clean_raw = clean_raw[3:].strip()
                if clean_raw.endswith("```"):
                    clean_raw = clean_raw[:-3].strip()

            print(f"Qwen API clean raw: {clean_raw}")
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
            return json.dumps({"success": False, "error": str(e)})

