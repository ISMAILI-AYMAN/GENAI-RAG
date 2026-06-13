"""Async Ollama HTTP client."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator
from typing import Any

import httpx

from sovereign_rag.config import get_settings


class OllamaError(RuntimeError):
    pass


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise


async def ollama_chat(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.1,
) -> str:
    settings = get_settings()
    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature},
    }
    url = f"{settings.ollama_host.rstrip('/')}/api/chat"
    async with httpx.AsyncClient(timeout=settings.ollama_timeout_s) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", {}).get("content", "")


async def ollama_chat_stream(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.1,
) -> AsyncIterator[str]:
    settings = get_settings()
    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": True,
        "options": {"temperature": temperature},
    }
    url = f"{settings.ollama_host.rstrip('/')}/api/chat"
    async with httpx.AsyncClient(timeout=settings.query_timeout_s) as client:
        async with client.stream("POST", url, json=payload) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line:
                    continue
                chunk = json.loads(line)
                token = chunk.get("message", {}).get("content", "")
                if token:
                    yield token


async def ollama_json(
    system: str,
    user: str,
    *,
    temperature: float = 0.0,
) -> dict[str, Any]:
    messages = [
        {"role": "system", "content": system + " Respond with valid JSON only."},
        {"role": "user", "content": user},
    ]
    for attempt in range(2):
        raw = await ollama_chat(messages, temperature=temperature)
        try:
            return _extract_json(raw)
        except (json.JSONDecodeError, ValueError):
            if attempt == 1:
                raise OllamaError(f"Failed to parse JSON: {raw[:200]}") from None
    raise OllamaError("unreachable")
