import json
from typing import Any
from google import genai
from google.genai import types
import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, Field

from app.ai.citation_verifier import RawCitation
from app.ai.prompt_guard import GuardedPrompt
from app.config import settings


class LLMProviderError(Exception):
    """Raised when the upstream LLM provider returns an error or invalid response."""


class LLMProviderTimeoutError(LLMProviderError):
    """Raised when the upstream LLM provider times out."""


class LLMQuotaExceededError(LLMProviderError):
    """Raised when the upstream LLM provider rejects due to quota/rate limit."""


class RawLLMResponse(BaseModel):
    answer: str
    citations: list[RawCitation] = Field(default_factory=list)
    abstained: bool = False


def _get_client() -> genai.Client:
    api_key = settings.gemini_api_key.strip()
    if not api_key:
        raise LLMProviderError("GEMINI_API_KEY chưa được cấu hình ở tầng máy chủ.")
    return genai.Client(api_key=api_key)


def embed_texts_gemini(texts: list[str]) -> NDArray[np.float32]:
    """Generate embeddings using Gemini Embedding API on the server."""
    client = _get_client()
    try:
        resp = client.models.embed_content(
            model=settings.gemini_embedding_model,
            contents=texts,
        )
        embeddings = resp.embeddings or []
        vectors = [list(e.values or []) for e in embeddings]
        if not vectors or len(vectors) != len(texts):
            raise LLMProviderError("Embedding response mismatch from Gemini API.")
        return np.array(vectors, dtype=np.float32)
    except LLMProviderError:
        raise
    except Exception as exc:
        msg = str(exc).lower()
        if "timeout" in msg or "deadline" in msg:
            raise LLMProviderTimeoutError("Gemini Embedding API timeout.") from exc
        if "quota" in msg or "429" in msg or "resource_exhausted" in msg:
            raise LLMQuotaExceededError("Gemini Embedding API vượt quá quota.") from exc
        raise LLMProviderError("Lỗi khi gọi Gemini Embedding API.") from exc


def generate_answer_gemini(prompt: GuardedPrompt) -> RawLLMResponse:
    """Call Gemini API with structured JSON output; never swallow or hardcode errors."""
    client = _get_client()
    try:
        response = client.models.generate_content(
            model=settings.gemini_chat_model,
            contents=prompt.user_content,
            config=types.GenerateContentConfig(
                system_instruction=prompt.system_instruction,
                temperature=0.1,
                response_mime_type="application/json",
                response_schema=RawLLMResponse,
            ),
        )
        text = response.text or ""
        if not text.strip():
            raise LLMProviderError("Gemini API trả về nội dung rỗng.")
        data: dict[str, Any] = json.loads(text)
        return RawLLMResponse.model_validate(data)
    except LLMProviderError:
        raise
    except Exception as exc:
        msg = str(exc).lower()
        if "timeout" in msg or "deadline" in msg:
            raise LLMProviderTimeoutError("Gemini API timeout.") from exc
        if "quota" in msg or "429" in msg or "resource_exhausted" in msg:
            raise LLMQuotaExceededError("Gemini API hết quota hoặc vượt giới hạn.") from exc
        raise LLMProviderError(f"Lỗi khi gọi Gemini API: {type(exc).__name__}") from exc
