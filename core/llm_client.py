"""LLM client wrappers (OpenAI Responses API & optional Google Gemini) with Pydantic validation."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from config.settings import Settings, is_google_api_key_format

logger = logging.getLogger(__name__)

ModelT = TypeVar("ModelT", bound=BaseModel)


class LLMServiceError(RuntimeError):
    """Raised when an LLM API call, configuration check, or JSON validation fails."""


class StructuredLLMClient(Protocol):
    """Protocol allowing clean dependency injection and mocking in tests."""

    @property
    def model(self) -> str: ...

    def generate_structured(
        self,
        *,
        instructions: str,
        user_input: str,
        response_model: type[ModelT],
        schema_name: str,
    ) -> ModelT: ...


def _parse_json_text(
    raw_text: str,
    response_model: type[ModelT],
    schema_name: str,
) -> ModelT:
    """Strictly parse raw JSON text into the target Pydantic schema."""
    if not raw_text.strip():
        raise LLMServiceError(
            f"AI model returned an empty response for schema '{schema_name}'."
        )
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        logger.error("Invalid JSON returned for schema %s: %s", schema_name, exc)
        raise LLMServiceError(
            f"AI model returned invalid JSON for '{schema_name}'."
        ) from exc

    try:
        return response_model.model_validate(payload)
    except ValidationError as exc:
        logger.error("Schema validation failed for %s: %s", schema_name, exc)
        raise LLMServiceError(
            f"AI model output failed structured validation for '{schema_name}'."
        ) from exc


class OpenAIResponsesClient:
    """Wrapper around the official OpenAI Python SDK Responses API."""

    provider_label = "OPENAI RESPONSES API"

    def __init__(self, settings: Settings) -> None:
        if not settings.has_openai_key:
            raise LLMServiceError(
                "OPENAI_API_KEY is not configured. Provide an OpenAI key in .env "
                "or run in explicitly labeled Demo Mode."
            )
        if is_google_api_key_format(settings.openai_api_key):
            raise LLMServiceError(
                "Key mismatch: OPENAI_API_KEY starts with a Google/Gemini key prefix "
                "(AQ.* or AIza*), not an OpenAI key (sk-*). To use Gemini, move the key "
                "to GEMINI_API_KEY and set GEMINI_MODEL=gemini-3.8-flash in .env "
                "(remove OPENAI_API_KEY / OPENAI_MODEL)."
            )

        from openai import OpenAI

        self._model = settings.openai_model
        self._client = OpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.openai_timeout_seconds,
            max_retries=settings.openai_max_retries,
        )

    @property
    def model(self) -> str:
        return self._model

    def generate_structured(
        self,
        *,
        instructions: str,
        user_input: str,
        response_model: type[ModelT],
        schema_name: str,
    ) -> ModelT:
        """Invoke the OpenAI Responses API and validate JSON into ``response_model``."""
        from openai import (
            APIConnectionError,
            APIError,
            APITimeoutError,
            AuthenticationError,
            BadRequestError,
            NotFoundError,
            RateLimitError,
        )

        logger.info(
            "Calling OpenAI Responses API | model=%s | schema=%s",
            self._model,
            schema_name,
        )
        try:
            response = self._client.responses.parse(
                model=self._model,
                instructions=instructions,
                input=user_input,
                text_format=response_model,
                temperature=0.2,
            )
            parsed = getattr(response, "output_parsed", None)
            if parsed is not None:
                if isinstance(parsed, response_model):
                    return parsed
                return response_model.model_validate(parsed)

            raw_text = getattr(response, "output_text", "") or ""
            return _parse_json_text(raw_text, response_model, schema_name)
        except AuthenticationError as exc:
            logger.error("OpenAI authentication failed (HTTP 401): %s", type(exc).__name__)
            raise LLMServiceError(
                "OpenAI authentication failed (HTTP 401). Verify that OPENAI_API_KEY "
                "is a valid OpenAI key (starting with sk-)."
            ) from exc
        except NotFoundError as exc:
            logger.error("OpenAI model/resource not found (HTTP 404): %s", self._model)
            raise LLMServiceError(
                f"OpenAI model '{self._model}' was not found (HTTP 404). "
                "Use a valid OpenAI model such as 'gpt-4.1-mini'."
            ) from exc
        except BadRequestError as exc:
            logger.error("OpenAI bad request (HTTP 400): %s", exc)
            raise LLMServiceError(
                f"OpenAI rejected the request for model '{self._model}' (HTTP 400). "
                "Verify model compatibility and configuration."
            ) from exc
        except APITimeoutError as exc:
            logger.error("OpenAI Responses API timeout: %s", exc)
            raise LLMServiceError(
                "The OpenAI API request timed out. Please retry in a moment."
            ) from exc
        except RateLimitError as exc:
            logger.error("OpenAI Responses API rate limit reached: %s", exc)
            raise LLMServiceError(
                "OpenAI API rate limit reached. Check your quota and retry shortly."
            ) from exc
        except APIConnectionError as exc:
            logger.error("OpenAI Responses API connection error: %s", exc)
            raise LLMServiceError(
                "Unable to connect to the OpenAI API. Verify your network access."
            ) from exc
        except APIError as exc:
            status = getattr(exc, "status_code", None)
            code_info = f" (HTTP {status})" if status else ""
            logger.error("OpenAI Responses API error%s: %s", code_info, type(exc).__name__)
            raise LLMServiceError(
                f"OpenAI API returned an error{code_info} while processing the request."
            ) from exc
        except LLMServiceError:
            raise
        except Exception as exc:
            logger.exception("Unexpected error during Responses API call")
            raise LLMServiceError(
                f"Unexpected error while invoking AI model ({type(exc).__name__})."
            ) from exc


def _schema_instructions(response_model: type[BaseModel]) -> str:
    """Append compact JSON schema instructions for providers using JSON mode."""
    schema_json = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
    return (
        "\n\nReturn ONLY a single valid JSON object strictly conforming to this "
        f"JSON Schema (no markdown code fences, no extra keys):\n{schema_json}"
    )


class GeminiClient:
    """Optional Google Gemini client via the official ``google-genai`` SDK."""

    provider_label = "GOOGLE GEMINI API"
    _DEFAULT_FALLBACK_MODELS = ("gemini-3.1-flash-lite", "gemini-3.5-flash-lite")

    def __init__(self, settings: Settings) -> None:
        if not settings.has_gemini_key:
            raise LLMServiceError(
                "GEMINI_API_KEY is not configured. Provide a Gemini API key in .env "
                "or run in explicitly labeled Demo Mode."
            )
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise LLMServiceError(
                "The 'google-genai' package is not installed. Run: pip install google-genai"
            ) from exc

        self._model = settings.gemini_model
        self._last_model_used = settings.gemini_model
        self._max_retries = max(1, settings.openai_max_retries)
        self._client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(
                timeout=int(settings.openai_timeout_seconds * 1000)
            ),
        )

    @property
    def model(self) -> str:
        return self._last_model_used

    def _candidate_models(self) -> list[str]:
        candidates = [self._model]
        for fallback in self._DEFAULT_FALLBACK_MODELS:
            if fallback not in candidates:
                candidates.append(fallback)
        return candidates

    def generate_structured(
        self,
        *,
        instructions: str,
        user_input: str,
        response_model: type[ModelT],
        schema_name: str,
    ) -> ModelT:
        """Invoke Google Gemini with transient retry/model failover and validate JSON."""
        from google.genai import types

        full_instructions = instructions + _schema_instructions(response_model)
        last_error: Exception | None = None
        last_model = self._model

        for candidate in self._candidate_models():
            last_model = candidate
            for attempt in range(1, self._max_retries + 1):
                logger.info(
                    "Calling Google Gemini API | model=%s | schema=%s | attempt=%d/%d",
                    candidate,
                    schema_name,
                    attempt,
                    self._max_retries,
                )
                try:
                    response: Any = self._client.models.generate_content(
                        model=candidate,
                        contents=user_input,
                        config=types.GenerateContentConfig(
                            system_instruction=full_instructions,
                            response_mime_type="application/json",
                            temperature=0.2,
                        ),
                    )
                    raw_text = getattr(response, "text", "") or ""
                    parsed = _parse_json_text(raw_text, response_model, schema_name)
                    self._last_model_used = candidate
                    return parsed
                except LLMServiceError:
                    raise
                except Exception as exc:
                    err_msg = str(exc)
                    last_error = exc
                    is_auth = (
                        "401" in err_msg
                        or "API_KEY_INVALID" in err_msg
                        or "UNAUTHENTICATED" in err_msg
                    )
                    if is_auth:
                        logger.error("Google Gemini authentication failed.")
                        raise LLMServiceError(
                            "Google Gemini authentication failed. Verify that GEMINI_API_KEY "
                            "is valid and active."
                        ) from exc

                    is_transient = any(
                        token in err_msg
                        for token in (
                            "503",
                            "UNAVAILABLE",
                            "504",
                            "DEADLINE_EXCEEDED",
                            "Timeout",
                            "timed out",
                            "429",
                            "RESOURCE_EXHAUSTED",
                        )
                    )
                    logger.warning(
                        "Google Gemini transient error | model=%s | attempt=%d/%d | %s",
                        candidate,
                        attempt,
                        self._max_retries,
                        type(exc).__name__,
                    )
                    if not is_transient:
                        break
                    if attempt < self._max_retries:
                        time.sleep(0.8 * attempt)

        assert last_error is not None
        err_msg = str(last_error)
        if "404" in err_msg or "NOT_FOUND" in err_msg:
            raise LLMServiceError(
                f"Google Gemini model '{self._model}' was not found. "
                "Check GEMINI_MODEL in .env (e.g., 'gemini-3.1-flash-lite')."
            ) from last_error
        if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
            raise LLMServiceError(
                "Google Gemini API quota/rate limit reached across available models. "
                "Please wait a moment and retry."
            ) from last_error
        if "503" in err_msg or "UNAVAILABLE" in err_msg:
            raise LLMServiceError(
                f"Google Gemini models ({', '.join(self._candidate_models())}) are "
                "temporarily overloaded (HTTP 503). Please retry shortly."
            ) from last_error
        if "504" in err_msg or "DEADLINE_EXCEEDED" in err_msg:
            raise LLMServiceError(
                f"Google Gemini model '{last_model}' timed out (HTTP 504). Please retry shortly."
            ) from last_error
        raise LLMServiceError(
            f"Google Gemini API returned an error ({type(last_error).__name__}) "
            "while processing the request."
        ) from last_error


def create_llm_client(settings: Settings) -> StructuredLLMClient | None:
    """Create the configured live LLM client, or return None in Demo Mode."""
    provider = settings.resolved_provider
    if provider == "demo":
        return None
    if provider == "gemini":
        return GeminiClient(settings)
    return OpenAIResponsesClient(settings)
