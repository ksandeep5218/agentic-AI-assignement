"""
Shared Ollama Client & LLM Utilities
Provides resilient access to Ollama LLM (llama3.2) and local vector embeddings.
"""

import json
import logging
import requests
from typing import Dict, Any, List, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OllamaClient")

OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2:latest"

class OllamaService:
    def __init__(self, base_url: str = OLLAMA_BASE_URL, default_model: str = DEFAULT_MODEL):
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model

    def check_health(self) -> Dict[str, Any]:
        """Check if Ollama server is running and which models are installed."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            if resp.status_code == 200:
                models = [m.get("name") for m in resp.json().get("models", [])]
                has_target = any(self.default_model.split(":")[0] in m for m in models)
                return {
                    "connected": True,
                    "models": models,
                    "target_model": self.default_model,
                    "model_available": has_target or len(models) > 0,
                    "active_model": self.default_model if has_target else (models[0] if models else "None")
                }
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
        return {
            "connected": False,
            "models": [],
            "target_model": self.default_model,
            "model_available": False,
            "error": "Cannot connect to Ollama. Make sure 'ollama serve' is running."
        }

    def generate(self, prompt: str, system: Optional[str] = None, model: Optional[str] = None, 
                 temperature: float = 0.7, json_mode: bool = False) -> str:
        """Direct text generation using Ollama REST API."""
        model_name = model or self.default_model
        payload: Dict[str, Any] = {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }
        if system:
            payload["system"] = system
        if json_mode:
            payload["format"] = "json"

        try:
            resp = requests.post(f"{self.base_url}/api/generate", json=payload, timeout=90)
            if resp.status_code == 200:
                data = resp.json()
                return data.get("response", "")
            else:
                logger.error(f"Ollama generation returned status {resp.status_code}: {resp.text}")
                return f"Error: Ollama returned status {resp.status_code}"
        except requests.exceptions.Timeout:
            logger.error("Ollama request timed out.")
            return "Error: Request to Ollama timed out. Please try again."
        except Exception as e:
            logger.error(f"Error querying Ollama: {e}")
            return f"Error communicating with Ollama: {str(e)}"

    def chat(self, messages: List[Dict[str, str]], model: Optional[str] = None, 
             temperature: float = 0.7, json_mode: bool = False) -> str:
        """Chat completion using Ollama Chat API."""
        model_name = model or self.default_model
        payload: Dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }
        if json_mode:
            payload["format"] = "json"

        try:
            resp = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=90)
            if resp.status_code == 200:
                data = resp.json()
                return data.get("message", {}).get("content", "")
            else:
                logger.error(f"Ollama chat error: {resp.text}")
                return f"Error: Ollama chat returned status {resp.status_code}"
        except Exception as e:
            logger.error(f"Error querying Ollama chat: {e}")
            return f"Error communicating with Ollama: {str(e)}"

    def get_embeddings(self, text: str, model: Optional[str] = None) -> List[float]:
        """Generate vector embeddings for given text via Ollama or fallback to normalized TF-IDF representation."""
        model_name = model or self.default_model
        try:
            resp = requests.post(
                f"{self.base_url}/api/embeddings",
                json={"model": model_name, "prompt": text},
                timeout=30
            )
            if resp.status_code == 200:
                emb = resp.json().get("embedding", [])
                if emb:
                    return emb
        except Exception as e:
            logger.debug(f"Ollama embedding endpoint error: {e}")
            
        # Deterministic lightweight hash/token embedding fallback if model does not support /api/embeddings
        import hashlib
        import numpy as np
        tokens = text.lower().split()
        dim = 384
        vec = np.zeros(dim, dtype=np.float32)
        for token in tokens:
            idx = int(hashlib.md5(token.encode()).hexdigest(), 16) % dim
            vec[idx] += 1.0
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

# Global singleton instance
ollama_service = OllamaService()
