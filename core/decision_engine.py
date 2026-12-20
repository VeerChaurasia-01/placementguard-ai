"""Groq LLM eligibility decision engine with strict JSON parsing and validation."""

import json
import re
from typing import Optional

from langchain_groq import ChatGroq
from pydantic import ValidationError

from config import settings
from core.schemas import EligibilityResult


def _extract_json_object(raw_text: str) -> str:
    """Safely extract the first valid JSON object from an LLM response."""
    text = (raw_text or "").strip()
    # Strip markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


def get_groq_llm(api_key: Optional[str] = None, model: Optional[str] = None) -> ChatGroq:
    """Instantiate the configured Groq chat model."""
    key = (api_key if api_key is not None else settings.GROQ_API_KEY).strip()
    model_name = (model if model is not None else settings.GROQ_MODEL).strip()
    if not key:
        raise ValueError(
            "GROQ_API_KEY is not configured. Please add it to your .env file or enter it in the sidebar."
        )
    if not model_name:
        raise ValueError(
            "GROQ_MODEL is not configured. Please set GROQ_MODEL in your .env file (e.g., llama-3.3-70b-versatile)."
        )
    return ChatGroq(
        api_key=key,
        model=model_name,
        temperature=0.0,
        max_tokens=1500,
    )


def evaluate_eligibility(
    student_id: str,
    company_name: str,
    policy_summary: str,
    documents_context: str,
    branch_hint: str = "",
    grad_year_hint: str = "",
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    max_retries: int = 2,
) -> EligibilityResult:
    """Run the eligibility prompt on Groq and return a strictly validated EligibilityResult."""
    template = settings.ELIGIBILITY_PROMPT_PATH.read_text(encoding="utf-8")
    prompt = template.format(
        student_id=student_id.strip().upper(),
        company_name=company_name.strip(),
        branch_hint=branch_hint.strip() or "Not provided",
        grad_year_hint=grad_year_hint.strip() or "Not provided",
        policy_summary=policy_summary,
        documents_context=documents_context,
    )

    llm = get_groq_llm(api_key=api_key, model=model)
    last_error = ""

    for attempt in range(max_retries + 1):
        try:
            call_prompt = prompt
            if attempt > 0:
                call_prompt += (
                    f"\n\nPREVIOUS OUTPUT WAS INVALID JSON ({last_error}). "
                    "Return ONLY a valid raw JSON object matching the required schema."
                )
            response = llm.invoke(call_prompt)
            raw_content = response.content if hasattr(response, "content") else str(response)
            json_str = _extract_json_object(str(raw_content))
            parsed = json.loads(json_str)

            # Force normalized identity fields
            parsed["student_id"] = student_id.strip().upper()
            parsed["company_name"] = company_name.strip()

            return EligibilityResult.model_validate(parsed)
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            last_error = str(exc)
            continue
        except Exception as exc:
            raise RuntimeError(f"Groq API request failed: {exc}") from exc

    raise RuntimeError(
        f"LLM failed to return valid structured JSON after {max_retries + 1} attempts. Last error: {last_error}"
    )
