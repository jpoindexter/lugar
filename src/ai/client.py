"""
AI client with automatic fallback from local to cloud models.

This module provides a unified interface for AI calls that:
1. Tries LM Studio (local, FREE) first
2. Falls back to Anthropic/OpenAI if local model fails
3. Logs all API calls and costs
4. Handles errors gracefully
"""

import time
from typing import Any

from litellm import completion
from litellm.exceptions import APIConnectionError, APIError

from src.config import settings
from src.logging_config import get_logger
from src.metrics import ai_errors_total, record_ai_request
from src.sentry_config import capture_ai_error


logger = get_logger(__name__)

# AI provider costs per million tokens
CLAUDE_HAIKU_INPUT_COST = 0.25
CLAUDE_HAIKU_OUTPUT_COST = 1.25
GPT35_INPUT_COST = 0.50
GPT35_OUTPUT_COST = 1.50


class AIClient:
    """
    Unified AI client with automatic fallback.

    Usage:
        client = AIClient()
        response = client.complete("Analyze this apartment...")
    """

    def __init__(self):
        """Initialize AI client."""
        self.primary_provider = settings.AI_PROVIDER
        self.fallback_provider = settings.AI_FALLBACK_PROVIDER
        self.logger = logger

    def _get_model_config(self, provider: str) -> dict[str, Any]:
        """
        Get configuration for specific provider.

        Args:
            provider: Provider name (lm_studio, anthropic, openai)

        Returns:
            Configuration dict for litellm
        """
        if provider == "lm_studio":
            return {
                "model": "openai/" + settings.LM_STUDIO_MODEL,  # litellm expects openai/ prefix
                "api_base": settings.LM_STUDIO_BASE_URL,
                "api_key": settings.LM_STUDIO_API_KEY,
            }
        if provider == "anthropic":
            model = (
                settings.AI_MODEL
                if settings.AI_MODEL.startswith("claude")
                else "claude-3-haiku-20240307"
            )
            return {
                "model": model,
                "api_key": settings.ANTHROPIC_API_KEY,
            }
        if provider == "openai":
            model = settings.AI_MODEL if settings.AI_MODEL.startswith("gpt") else "gpt-3.5-turbo"
            return {
                "model": model,
                "api_key": settings.OPENAI_API_KEY,
            }
        raise ValueError(f"Unknown provider: {provider}")

    def _build_messages(
        self, prompt: str, system_prompt: str | None = None
    ) -> list[dict[str, str]]:
        """
        Build message list for AI completion.

        Args:
            prompt: User prompt
            system_prompt: System prompt (optional)

        Returns:
            List of message dicts for litellm
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return messages

    def _calculate_cost(self, provider: str, tokens_in: int, tokens_out: int) -> float:
        """
        Calculate cost for cloud providers.

        Args:
            provider: Provider name
            tokens_in: Input tokens
            tokens_out: Output tokens

        Returns:
            Cost in dollars (0.0 for local models)
        """
        if provider == "lm_studio":
            return 0.0
        if provider == "anthropic":
            return (tokens_in / 1_000_000 * CLAUDE_HAIKU_INPUT_COST) + (
                tokens_out / 1_000_000 * CLAUDE_HAIKU_OUTPUT_COST
            )
        if provider == "openai":
            return (tokens_in / 1_000_000 * GPT35_INPUT_COST) + (
                tokens_out / 1_000_000 * GPT35_OUTPUT_COST
            )
        return 0.0

    def _call_provider(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float | None,
        max_tokens: int | None,
    ) -> Any:
        """
        Call a single AI provider.

        Args:
            provider: Provider name
            messages: Message list
            temperature: Temperature override
            max_tokens: Max tokens override

        Returns:
            Raw response from litellm
        """
        config = self._get_model_config(provider)
        return completion(
            **config,
            messages=messages,
            temperature=temperature or settings.AI_TEMPERATURE,
            max_tokens=max_tokens or settings.AI_MAX_TOKENS,
        )

    def _extract_response(self, response: Any, provider: str, start_time: float) -> dict[str, Any]:
        """
        Extract content, tokens, and calculate cost from response.

        Args:
            response: Raw litellm response
            provider: Provider name
            start_time: Request start time

        Returns:
            Processed response dict
        """
        duration = time.time() - start_time
        content = response.choices[0].message.content
        tokens_in = response.usage.prompt_tokens
        tokens_out = response.usage.completion_tokens
        cost = self._calculate_cost(provider, tokens_in, tokens_out)

        # Determine model name
        if provider == "lm_studio":
            model = settings.LM_STUDIO_MODEL
        else:
            config = self._get_model_config(provider)
            model = config["model"]

        # Record metrics
        record_ai_request(
            provider=provider,
            model=model,
            operation="filter",
            duration=duration,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost=cost,
        )

        return {
            "content": content,
            "provider": provider,
            "model": model,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost": cost,
            "duration": duration,
        }

    def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """
        Get AI completion with automatic fallback.

        Args:
            prompt: User prompt
            system_prompt: System prompt (optional)
            temperature: Temperature override (default from settings)
            max_tokens: Max tokens override (default from settings)

        Returns:
            {
                "content": "AI response text",
                "provider": "lm_studio",
                "model": "llama-3.1-8b-instruct",
                "tokens_in": 150,
                "tokens_out": 75,
                "cost": 0.0,  # Always 0 for local models
                "duration": 1.5
            }

        Raises:
            Exception: If all providers fail
        """
        start_time = time.time()
        messages = self._build_messages(prompt, system_prompt)

        # Try primary provider first
        try:
            self.logger.info(
                "ai_request_starting",
                provider=self.primary_provider,
                model=settings.AI_MODEL,
            )

            response = self._call_provider(self.primary_provider, messages, temperature, max_tokens)
            result = self._extract_response(response, self.primary_provider, start_time)

            self.logger.info(
                "ai_request_success",
                provider=self.primary_provider,
                tokens_in=result["tokens_in"],
                tokens_out=result["tokens_out"],
                duration=result["duration"],
                cost=result["cost"],
            )

            return result

        except (APIConnectionError, APIError, Exception) as e:
            self.logger.warning(
                "ai_request_failed_trying_fallback",
                provider=self.primary_provider,
                error=str(e),
                fallback_provider=self.fallback_provider,
            )

            ai_errors_total.labels(
                provider=self.primary_provider,
                error_type=type(e).__name__,
            ).inc()

            # If primary fails and we have fallback, try it
            if self.fallback_provider:
                try:
                    self.logger.info(
                        "ai_request_fallback",
                        provider=self.fallback_provider,
                    )

                    response = self._call_provider(
                        self.fallback_provider, messages, temperature, max_tokens
                    )
                    result = self._extract_response(response, self.fallback_provider, start_time)

                    self.logger.info(
                        "ai_request_fallback_success",
                        provider=self.fallback_provider,
                        tokens_in=result["tokens_in"],
                        tokens_out=result["tokens_out"],
                        duration=result["duration"],
                        cost=result["cost"],
                    )

                    return result

                except Exception as fallback_error:
                    self.logger.error(
                        "ai_request_all_providers_failed",
                        primary_provider=self.primary_provider,
                        fallback_provider=self.fallback_provider,
                        fallback_error=str(fallback_error),
                    )

                    ai_errors_total.labels(
                        provider=self.fallback_provider,
                        error_type=type(fallback_error).__name__,
                    ).inc()

                    capture_ai_error(
                        listing_id=0,
                        error=fallback_error,
                        operation="filter",
                        primary_provider=self.primary_provider,
                        fallback_provider=self.fallback_provider,
                    )

                    raise Exception(
                        f"All AI providers failed: {e!s}, {fallback_error!s}"
                    ) from fallback_error
            else:
                # No fallback configured
                self.logger.error(
                    "ai_request_failed_no_fallback",
                    provider=self.primary_provider,
                    error=str(e),
                )
                capture_ai_error(listing_id=0, error=e, operation="filter")
                raise Exception(f"AI request failed: {e!s}") from e


def get_ai_client() -> AIClient:
    """
    Get AI client instance.

    Returns:
        AIClient instance
    """
    return AIClient()
