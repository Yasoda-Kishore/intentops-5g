"""LLM client settings. Works with Groq (default) or any OpenAI-compatible server such as Ollama."""
import os
from functools import lru_cache

from dotenv import load_dotenv
from openai import OpenAI

from intentops.kpi import ROOT

load_dotenv(ROOT / ".env")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
LLM_REASONING_EFFORT = os.getenv("LLM_REASONING_EFFORT", "low")


@lru_cache
def client() -> OpenAI:
    return OpenAI(base_url=LLM_BASE_URL, api_key=os.getenv("LLM_API_KEY", "ollama"), max_retries=6)


def extra_args() -> dict:
    return {"reasoning_effort": LLM_REASONING_EFFORT} if LLM_REASONING_EFFORT else {}
