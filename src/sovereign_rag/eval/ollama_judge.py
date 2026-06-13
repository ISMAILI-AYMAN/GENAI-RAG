"""Ollama-backed judge for DeepEval."""

from __future__ import annotations

import asyncio

from deepeval.models import DeepEvalBaseLLM

from sovereign_rag.agents.ollama_client import ollama_chat
from sovereign_rag.config import get_settings


class OllamaJudge(DeepEvalBaseLLM):
    """Local Ollama model for DeepEval metrics."""

    def __init__(self) -> None:
        settings = get_settings()
        self.model_name = settings.ollama_model

    def load_model(self) -> None:
        return None

    def generate(self, prompt: str) -> str:
        return asyncio.run(
            ollama_chat(
                [{"role": "user", "content": prompt}],
                temperature=0.0,
            )
        )

    async def a_generate(self, prompt: str) -> str:
        return await ollama_chat(
            [{"role": "user", "content": prompt}],
            temperature=0.0,
        )

    def get_model_name(self) -> str:
        return self.model_name
