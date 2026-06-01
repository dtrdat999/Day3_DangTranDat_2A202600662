import os
import time
import google.generativeai as genai
from typing import Dict, Any, Optional, Generator
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger

class GeminiProvider(LLMProvider):
    def __init__(self, model_name: Optional[str] = None, api_key: Optional[str] = None):
        actual_model = model_name or os.getenv("DEFAULT_MODEL") or "gemini-2.5-flash-lite"
        super().__init__(actual_model, api_key)
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(actual_model)

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        start_time = time.time()
        
        # In Gemini, system instruction is passed during model initialization or as a prefix
        # For simplicity in this lab, we'll prepend it if provided
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"System: {system_prompt}\n\nUser: {prompt}"

        max_retries = 5
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(full_prompt)
                break
            except Exception as e:
                if "429" in str(e) or "Quota exceeded" in str(e):
                    if attempt < max_retries - 1:
                        logger.info(f"Rate limit hit. Waiting 65 seconds before retry {attempt + 1}...")
                        time.sleep(65)
                    else:
                        raise e
                else:
                    raise e

        end_time = time.time()
        latency_ms = int((end_time - start_time) * 1000)

        # Gemini usage data is in response.usage_metadata
        content = response.text
        usage = {
            "prompt_tokens": response.usage_metadata.prompt_token_count,
            "completion_tokens": response.usage_metadata.candidates_token_count,
            "total_tokens": response.usage_metadata.total_token_count
        }

        return {
            "content": content,
            "usage": usage,
            "latency_ms": latency_ms,
            "provider": "google"
        }

    def stream(self, prompt: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"System: {system_prompt}\n\nUser: {prompt}"

        response = self.model.generate_content(full_prompt, stream=True)
        for chunk in response:
            yield chunk.text
