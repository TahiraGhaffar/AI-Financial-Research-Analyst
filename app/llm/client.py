"""
Ollama client wrapper supporting chat/completion requests with error handling and fallback/mocking.
"""

import logging
import os
from typing import List, Dict, Any, Optional
import requests

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_MODEL", "tinyllama:latest")
        self.timeout = int(os.getenv("OLLAMA_TIMEOUT", 600))

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False
        }
        if system_prompt:
            payload["system"] = system_prompt

        try:
            response = requests.post(url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}. Returning fallback response.")
            return  "Error: Unable to connect to local LLM server or generate response."
