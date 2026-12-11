"""The only place that talks to a language model. Switch provider with LLM_PROVIDER in .env.

Ollama (local) is the default: package data never leaves this machine. The Gemini branch exists for
completeness but stays off for the hackathon package (its terms forbid sharing the material).
"""
import re

import httpx

from app.core.config import settings


class LLMUnavailable(Exception):
    """The provider could not be reached or did not answer in time."""


async def generate_response(prompt: str, system_prompt: str = "") -> str:
    if settings.LLM_PROVIDER == "ollama":
        return await _call_ollama(prompt, system_prompt)
    elif settings.LLM_PROVIDER == "gemini":
        return await _call_gemini(prompt, system_prompt)
    raise LLMUnavailable(f"unknown LLM_PROVIDER {settings.LLM_PROVIDER!r}")


def model_name() -> str:
    return settings.OLLAMA_MODEL if settings.LLM_PROVIDER == "ollama" else settings.GEMINI_MODEL


async def _call_ollama(prompt: str, system_prompt: str) -> str:
    body = {"model": settings.OLLAMA_MODEL, "stream": False, "think": False,
            "messages": ([{"role": "system", "content": system_prompt}] if system_prompt else []) + [{"role": "user", "content": prompt}],
            "options": {"temperature": 0.2, "num_predict": 220}}
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_S) as client:
            r = await client.post(f"{settings.OLLAMA_URL.rstrip('/')}/api/chat", json=body)
            r.raise_for_status()
    except (httpx.HTTPError, OSError) as exc:
        raise LLMUnavailable(f"Ollama: {type(exc).__name__}") from exc
    return _strip_thinking(r.json().get("message", {}).get("content", ""))


async def _call_gemini(prompt: str, system_prompt: str) -> str:
    if not settings.GEMINI_API_KEY:
        raise LLMUnavailable("Gemini: no GEMINI_API_KEY")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300}}
    if system_prompt:
        body["systemInstruction"] = {"parts": [{"text": system_prompt}]}
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_S) as client:
            r = await client.post(url, json=body, headers={"x-goog-api-key": settings.GEMINI_API_KEY})
            r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (httpx.HTTPError, OSError, KeyError, IndexError) as exc:
        raise LLMUnavailable(f"Gemini: {type(exc).__name__}") from exc


def _strip_thinking(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
