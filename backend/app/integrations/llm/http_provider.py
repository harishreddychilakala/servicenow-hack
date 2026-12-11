import json
import httpx
from pydantic import ValidationError

from app.core.config import get_settings
from app.integrations.llm.base import (
    BaseLLMProvider,
    LLMProviderResult,
    LLMProviderUnavailableError,
)
from app.schemas.triage import LLMAnalyzeInput, LLMStructuredResponse


class HTTPExternalLLMProvider(BaseLLMProvider):
    """
    Adapter for an external OpenAI-compatible chat completions endpoint.
    Configured solely through environment variables (LLM_API_BASE_URL, LLM_API_KEY, LLM_MODEL).
    """

    provider_name = "http_external"
    is_mock = False

    def analyze_concern(self, payload: LLMAnalyzeInput) -> LLMProviderResult:
        settings = get_settings()
        if not settings.LLM_API_BASE_URL or not settings.LLM_API_KEY or not settings.LLM_MODEL:
            raise LLMProviderUnavailableError(
                "External HTTP LLM provider is not fully configured."
            )

        messages = [
            {
                "role": "system",
                "content": (
                    f"{self.SYSTEM_INSTRUCTIONS} "
                    f"Valid department codes: {', '.join(payload.available_department_codes)}. "
                    "Return JSON with keys: student_reply, concern_category, urgency, "
                    "suggested_department_code, recommendation_reason, case_summary, "
                    "requires_human_review, recommended_next_steps."
                ),
            }
        ]
        for msg in payload.conversation_history[-8:]:
            role = "user" if msg.sender_type == "STUDENT" else "assistant"
            messages.append({"role": role, "content": msg.content})
        messages.append({"role": "user", "content": payload.latest_message})

        endpoint = settings.LLM_API_BASE_URL.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.LLM_API_KEY}",
            "Content-Type": "application/json",
        }
        body = {
            "model": settings.LLM_MODEL,
            "messages": messages,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }

        try:
            with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                response = client.post(endpoint, headers=headers, json=body)
                response.raise_for_status()
                raw_data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise LLMProviderUnavailableError(f"External LLM request failed: {exc}") from exc

        try:
            content = raw_data["choices"][0]["message"]["content"]
            parsed = json.loads(content) if isinstance(content, str) else content
            structured = LLMStructuredResponse.model_validate(parsed)
        except (KeyError, IndexError, TypeError, ValueError, ValidationError) as exc:
            raise LLMProviderUnavailableError(
                f"External LLM returned invalid structured output: {exc}"
            ) from exc

        return LLMProviderResult(
            provider_name=self.provider_name,
            is_mock=False,
            is_fallback=False,
            structured=structured,
            raw_payload={"model": settings.LLM_MODEL, "usage": raw_data.get("usage")},
        )
