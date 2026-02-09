"""
Local Qwen3 LLM Integration
Handles local Qwen3 model loading and inference.
Supports text-only and multimodal (image/audio/video/document) user prompts via call_qwen_api.
"""
from typing import List, Dict, Optional, Any
import os
import base64

from huggingface_hub import snapshot_download
from transformers import AutoModel, AutoTokenizer, AutoConfig
import torch



# import soundfile as sf


import torch
import aiohttp
import asyncio
import json

class Qwen3OmniModel:
    
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path or os.getenv("QWEN3_OMNI_MODEL_PATH", "Qwen3-4B-GGUF")
        self.tokenizer = None
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._load_model()
    
    def _load_model(self):
        """Load Qwen3 Omni model and tokenizer"""
        try:
            print(f"Loading Qwen3 Omni model from {self.model_path}...")
           
            # print("Downloading model...")
            # model_path = snapshot_download(
            #     repo_id="Qwen/Qwen2.5-Omni-3B",
            #     local_dir="./models/qwen2.5-omni-3b",  # Save locally
            #     force_download=True
            # )

            # print(f"Model downloaded to: {model_path}")
            model_path = "./models/Qwen2.5-Omni-3B"

            # Now load from local files
            config = AutoConfig.from_pretrained(model_path, trust_remote_code=True, local_files_only=True)
            print(f"Model type: {config.model_type}")
            print(f"Architectures: {config.architectures}")

            # Option A: Try AutoModel instead of AutoModelForCausalLM
            self.model = AutoModel.from_pretrained(
                model_path,
                torch_dtype="auto",
                device_map="auto",
                trust_remote_code=True,
                local_files_only=True
            )


             # Check what class it actually loaded
            print(f"Model class: {type(model).__name__}")

            print("Qwen3 Omni model loaded successfully")
        except Exception as e:
            print(f"Error loading Qwen3 Omni model: {e}")
            print(f"Could not import Qwen2.5 classes: {e}")
            self.model = None
            self.tokenizer = None


    async def solve(self, messages: List[Dict[str, str]], user_query: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            result = await self.generate(messages, user_query, attachments)
            return result
        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)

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
            print(f"Content Type: {content_type}")
        except Exception:
            return None
        if content_type.startswith("image/"):
            return {"type": "image", "path": data_url}
        if content_type.startswith("audio/"):
            return {"type": "audio", "path": data_url}
        if content_type.startswith("video/"):
            return {"type": "video", "path": data_url}
        if content_type.startswith("document/"):
            return {"type": "document_url", "document_url": {"url": data_url}}

    async def generate(self, messages: List[Dict[str, str]], user_prompt: str, attachments: Optional[List[Dict[str, Any]]] = None) -> str:
        try:
            
            user_content: Any
            if attachments:
                content_parts = [{"type": "text", "text": (user_prompt or "").strip() or "(No text)"}]
                for att in attachments:
                    part = self._attachment_to_content_part(att)
                    if part:
                        content_parts.append(part)
                user_content = content_parts
            else:
                user_content = (user_prompt or "").strip()

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ]

            inputs = self.processor.apply_chat_template(
                conversations,
                load_audio_from_video=True,
                add_generation_prompt=True,
                tokenize=True,
                return_dict=True,
                return_tensors="pt",
                fps=1,

                # kwargs to be passed to `Qwen2-5-OmniProcessor`
                padding=True,
                use_audio_in_video=True,
            ).to(model.device)

            # Generation params for audio or text can be different and have to be prefixed with `thinker_` or `talker_`
            text_ids, audio = self.model.generate(**inputs, use_audio_in_video=True, thinker_do_sample=False, talker_do_sample=True)
            text = self.processor.batch_decode(text_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            print(f"Text: {text}")

        except Exception as e:
            print("Error:", str(e))
            return "I apologize, but I encountered an error: " + str(e)
        