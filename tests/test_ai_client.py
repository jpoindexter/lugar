"""
Tests for AI client with automatic fallback.

This module tests the AIClient class which provides a unified interface
for AI calls with automatic fallback from local to cloud models.
"""

from unittest.mock import MagicMock, patch

import pytest
from litellm.exceptions import APIConnectionError, APIError


@pytest.mark.unit
@pytest.mark.ai
class TestAIClientInitialization:
    """Tests for AIClient initialization."""

    def test_init_uses_settings_for_providers(self):
        """Test that AIClient uses settings for provider configuration.

        Verifies that the client correctly reads primary and fallback
        providers from the settings module.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"

            from src.ai.client import AIClient

            client = AIClient()

            assert client.primary_provider == "lm_studio"
            assert client.fallback_provider == "anthropic"

    def test_init_with_no_fallback_provider(self):
        """Test AIClient initialization when no fallback is configured.

        Verifies that the client handles None fallback provider correctly.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "openai"
            mock_settings.AI_FALLBACK_PROVIDER = None

            from src.ai.client import AIClient

            client = AIClient()

            assert client.primary_provider == "openai"
            assert client.fallback_provider is None


@pytest.mark.unit
@pytest.mark.ai
class TestGetModelConfig:
    """Tests for _get_model_config method."""

    def test_get_model_config_lm_studio(self):
        """Test configuration for LM Studio provider.

        Verifies that LM Studio config includes correct model prefix,
        base URL, and API key from settings.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-studio-key"

            from src.ai.client import AIClient

            client = AIClient()
            config = client._get_model_config("lm_studio")

            assert config["model"] == "openai/llama-3.1-8b-instruct"
            assert config["api_base"] == "http://localhost:1234/v1"
            assert config["api_key"] == "lm-studio-key"

    def test_get_model_config_anthropic(self):
        """Test configuration for Anthropic provider.

        Verifies that Anthropic config uses Claude Haiku model
        and correct API key.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.ANTHROPIC_API_KEY = "sk-ant-test-key"

            from src.ai.client import AIClient

            client = AIClient()
            config = client._get_model_config("anthropic")

            assert config["model"] == "claude-3-haiku-20240307"
            assert config["api_key"] == "sk-ant-test-key"

    def test_get_model_config_openai(self):
        """Test configuration for OpenAI provider.

        Verifies that OpenAI config uses GPT-3.5-turbo model
        and correct API key.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "openai"
            mock_settings.OPENAI_API_KEY = "sk-test-openai-key"

            from src.ai.client import AIClient

            client = AIClient()
            config = client._get_model_config("openai")

            assert config["model"] == "gpt-3.5-turbo"
            assert config["api_key"] == "sk-test-openai-key"

    def test_get_model_config_unknown_provider(self):
        """Test that unknown provider raises ValueError.

        Verifies that requesting config for an unknown provider
        raises an appropriate error.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = None

            from src.ai.client import AIClient

            client = AIClient()

            with pytest.raises(ValueError, match="Unknown provider: invalid_provider"):
                client._get_model_config("invalid_provider")


@pytest.mark.unit
@pytest.mark.ai
class TestCompleteSuccess:
    """Tests for complete() method success cases."""

    def test_complete_success_with_primary_provider(self):
        """Test successful completion with primary provider.

        Verifies that a successful API call returns the expected
        response structure with content, provider info, and metrics.
        """
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "This is a great apartment"
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion", return_value=mock_response) as mock_completion,
            patch("src.ai.client.record_ai_request") as mock_record,
        ):
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"

            from src.ai.client import AIClient

            client = AIClient()
            result = client.complete("Analyze this apartment")

            assert result["content"] == "This is a great apartment"
            assert result["provider"] == "lm_studio"
            assert result["model"] == "llama-3.1-8b-instruct"
            assert result["tokens_in"] == 100
            assert result["tokens_out"] == 50
            assert result["cost"] == 0.0
            assert "duration" in result

            mock_completion.assert_called_once()
            mock_record.assert_called_once()

    def test_complete_with_system_prompt(self):
        """Test completion includes system prompt in messages.

        Verifies that when a system prompt is provided, it's included
        in the messages sent to the API.
        """
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_response.usage.prompt_tokens = 150
        mock_response.usage.completion_tokens = 25

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion", return_value=mock_response) as mock_completion,
            patch("src.ai.client.record_ai_request"),
        ):
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = None
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"

            from src.ai.client import AIClient

            client = AIClient()
            client.complete("User prompt", system_prompt="You are an apartment analyzer")

            call_args = mock_completion.call_args
            messages = call_args.kwargs["messages"]

            assert len(messages) == 2
            assert messages[0]["role"] == "system"
            assert messages[0]["content"] == "You are an apartment analyzer"
            assert messages[1]["role"] == "user"
            assert messages[1]["content"] == "User prompt"

    def test_complete_with_custom_temperature_and_max_tokens(self):
        """Test completion with custom temperature and max_tokens.

        Verifies that custom parameters override settings defaults.
        """
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion", return_value=mock_response) as mock_completion,
            patch("src.ai.client.record_ai_request"),
        ):
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = None
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"

            from src.ai.client import AIClient

            client = AIClient()
            client.complete("Prompt", temperature=0.3, max_tokens=500)

            call_args = mock_completion.call_args
            assert call_args.kwargs["temperature"] == 0.3
            assert call_args.kwargs["max_tokens"] == 500


@pytest.mark.unit
@pytest.mark.ai
class TestCompleteFallback:
    """Tests for complete() method fallback behavior."""

    def test_complete_fallback_when_primary_fails(self):
        """Test fallback to secondary provider when primary fails.

        Verifies that when primary provider raises an exception,
        the client automatically tries the fallback provider.
        """
        mock_fallback_response = MagicMock()
        mock_fallback_response.choices = [MagicMock()]
        mock_fallback_response.choices[0].message.content = "Fallback response"
        mock_fallback_response.usage.prompt_tokens = 100
        mock_fallback_response.usage.completion_tokens = 50

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.record_ai_request") as mock_record,
            patch("src.ai.client.ai_errors_total") as mock_errors,
        ):
            # Primary fails, fallback succeeds
            mock_completion.side_effect = [
                APIConnectionError("Connection failed", llm_provider="lm_studio", model="test"),
                mock_fallback_response,
            ]

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"
            mock_settings.ANTHROPIC_API_KEY = "sk-ant-key"

            from src.ai.client import AIClient

            client = AIClient()
            result = client.complete("Analyze this")

            assert result["content"] == "Fallback response"
            assert result["provider"] == "anthropic"
            assert result["model"] == "claude-3-haiku-20240307"
            assert mock_completion.call_count == 2
            mock_errors.labels.assert_called()

    def test_complete_fallback_api_error(self):
        """Test fallback when primary raises APIError.

        Verifies that APIError triggers fallback behavior.
        """
        mock_fallback_response = MagicMock()
        mock_fallback_response.choices = [MagicMock()]
        mock_fallback_response.choices[0].message.content = "OK"
        mock_fallback_response.usage.prompt_tokens = 50
        mock_fallback_response.usage.completion_tokens = 25

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.record_ai_request"),
            patch("src.ai.client.ai_errors_total"),
        ):
            mock_completion.side_effect = [
                APIError("API Error", llm_provider="lm_studio", model="test", status_code=500),
                mock_fallback_response,
            ]

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "openai"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"
            mock_settings.OPENAI_API_KEY = "sk-openai-key"

            from src.ai.client import AIClient

            client = AIClient()
            result = client.complete("Test")

            assert result["provider"] == "openai"
            assert result["model"] == "gpt-3.5-turbo"


@pytest.mark.unit
@pytest.mark.ai
class TestCompleteCostCalculation:
    """Tests for cost calculation in complete() method."""

    def test_complete_cost_calculation_anthropic(self):
        """Test cost calculation for Anthropic fallback.

        Verifies that Anthropic costs are calculated correctly:
        - Input: $0.25/M tokens
        - Output: $1.25/M tokens
        """
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_response.usage.prompt_tokens = 1000  # 1K input tokens
        mock_response.usage.completion_tokens = 500  # 500 output tokens

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.record_ai_request"),
            patch("src.ai.client.ai_errors_total"),
        ):
            mock_completion.side_effect = [
                APIConnectionError("Failed", llm_provider="lm_studio", model="test"),
                mock_response,
            ]

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"
            mock_settings.ANTHROPIC_API_KEY = "sk-ant-key"

            from src.ai.client import AIClient

            client = AIClient()
            result = client.complete("Test")

            # Expected: (1000/1M * 0.25) + (500/1M * 1.25)
            # = 0.00025 + 0.000625 = 0.000875
            expected_cost = (1000 / 1_000_000 * 0.25) + (500 / 1_000_000 * 1.25)
            assert result["cost"] == pytest.approx(expected_cost)

    def test_complete_cost_calculation_openai(self):
        """Test cost calculation for OpenAI fallback.

        Verifies that OpenAI costs are calculated correctly:
        - Input: $0.50/M tokens
        - Output: $1.50/M tokens
        """
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_response.usage.prompt_tokens = 2000  # 2K input tokens
        mock_response.usage.completion_tokens = 1000  # 1K output tokens

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.record_ai_request"),
            patch("src.ai.client.ai_errors_total"),
        ):
            mock_completion.side_effect = [
                Exception("Primary failed"),
                mock_response,
            ]

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "openai"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"
            mock_settings.OPENAI_API_KEY = "sk-openai-key"

            from src.ai.client import AIClient

            client = AIClient()
            result = client.complete("Test")

            # Expected: (2000/1M * 0.50) + (1000/1M * 1.50)
            # = 0.001 + 0.0015 = 0.0025
            expected_cost = (2000 / 1_000_000 * 0.50) + (1000 / 1_000_000 * 1.50)
            assert result["cost"] == pytest.approx(expected_cost)

    def test_complete_cost_zero_for_local_primary(self):
        """Test that local models always have zero cost.

        Verifies that LM Studio (local) responses have cost=0.0.
        """
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_response.usage.prompt_tokens = 5000
        mock_response.usage.completion_tokens = 2000

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion", return_value=mock_response),
            patch("src.ai.client.record_ai_request"),
        ):
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"

            from src.ai.client import AIClient

            client = AIClient()
            result = client.complete("Test")

            assert result["cost"] == 0.0


@pytest.mark.unit
@pytest.mark.ai
class TestCompleteFailures:
    """Tests for complete() method failure cases."""

    def test_complete_raises_when_all_providers_fail(self):
        """Test that exception is raised when all providers fail.

        Verifies that when both primary and fallback providers fail,
        an appropriate exception is raised with error details.
        """
        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.ai_errors_total"),
            patch("src.ai.client.capture_ai_error"),
        ):
            mock_completion.side_effect = [
                APIConnectionError("Primary failed", llm_provider="lm_studio", model="test"),
                Exception("Fallback also failed"),
            ]

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"
            mock_settings.ANTHROPIC_API_KEY = "sk-ant-key"

            from src.ai.client import AIClient

            client = AIClient()

            with pytest.raises(Exception, match="All AI providers failed"):
                client.complete("Test")

    def test_complete_raises_when_no_fallback_configured(self):
        """Test that exception is raised when primary fails and no fallback.

        Verifies that when primary fails and no fallback is configured,
        an appropriate exception is raised.
        """
        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.ai_errors_total"),
            patch("src.ai.client.capture_ai_error"),
        ):
            mock_completion.side_effect = APIConnectionError(
                "Connection failed", llm_provider="lm_studio", model="test"
            )

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = None
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"

            from src.ai.client import AIClient

            client = AIClient()

            with pytest.raises(Exception, match="AI request failed"):
                client.complete("Test")


@pytest.mark.unit
@pytest.mark.ai
class TestCompleteMetrics:
    """Tests for metrics recording in complete() method."""

    def test_complete_records_metrics_on_success(self):
        """Test that metrics are recorded on successful completion.

        Verifies that record_ai_request is called with correct parameters.
        """
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion", return_value=mock_response),
            patch("src.ai.client.record_ai_request") as mock_record,
        ):
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = None
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"

            from src.ai.client import AIClient

            client = AIClient()
            client.complete("Test")

            mock_record.assert_called_once()
            call_kwargs = mock_record.call_args.kwargs
            assert call_kwargs["provider"] == "lm_studio"
            assert call_kwargs["model"] == "llama-3.1-8b-instruct"
            assert call_kwargs["operation"] == "filter"
            assert call_kwargs["tokens_in"] == 100
            assert call_kwargs["tokens_out"] == 50
            assert call_kwargs["cost"] == 0.0
            assert "duration" in call_kwargs

    def test_complete_records_error_metrics_on_failure(self):
        """Test that error metrics are recorded when provider fails.

        Verifies that ai_errors_total counter is incremented.
        """
        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.ai_errors_total") as mock_errors,
            patch("src.ai.client.capture_ai_error"),
        ):
            mock_completion.side_effect = APIConnectionError(
                "Failed", llm_provider="lm_studio", model="test"
            )

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = None
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"

            from src.ai.client import AIClient

            client = AIClient()

            with pytest.raises(Exception):
                client.complete("Test")

            mock_errors.labels.assert_called_with(
                provider="lm_studio",
                error_type="APIConnectionError",
            )

    def test_complete_records_metrics_for_fallback(self):
        """Test that metrics are recorded for fallback provider.

        Verifies that when fallback succeeds, metrics include fallback info.
        """
        mock_fallback_response = MagicMock()
        mock_fallback_response.choices = [MagicMock()]
        mock_fallback_response.choices[0].message.content = "Fallback"
        mock_fallback_response.usage.prompt_tokens = 200
        mock_fallback_response.usage.completion_tokens = 100

        with (
            patch("src.ai.client.settings") as mock_settings,
            patch("src.ai.client.completion") as mock_completion,
            patch("src.ai.client.record_ai_request") as mock_record,
            patch("src.ai.client.ai_errors_total"),
        ):
            mock_completion.side_effect = [
                Exception("Primary failed"),
                mock_fallback_response,
            ]

            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"
            mock_settings.AI_MODEL = "llama-3.1-8b-instruct"
            mock_settings.AI_TEMPERATURE = 0.7
            mock_settings.AI_MAX_TOKENS = 1000
            mock_settings.LM_STUDIO_MODEL = "llama-3.1-8b-instruct"
            mock_settings.LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
            mock_settings.LM_STUDIO_API_KEY = "lm-key"
            mock_settings.ANTHROPIC_API_KEY = "sk-ant-key"

            from src.ai.client import AIClient

            client = AIClient()
            client.complete("Test")

            # Verify the second call (fallback) recorded metrics
            call_kwargs = mock_record.call_args.kwargs
            assert call_kwargs["provider"] == "anthropic"
            assert call_kwargs["model"] == "claude-3-haiku-20240307"


@pytest.mark.unit
@pytest.mark.ai
class TestGetAIClient:
    """Tests for get_ai_client factory function."""

    def test_get_ai_client_returns_ai_client_instance(self):
        """Test that get_ai_client returns an AIClient instance.

        Verifies that the factory function creates and returns
        a properly configured AIClient.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"

            from src.ai.client import AIClient, get_ai_client

            client = get_ai_client()

            assert isinstance(client, AIClient)
            assert client.primary_provider == "lm_studio"
            assert client.fallback_provider == "anthropic"

    def test_get_ai_client_returns_new_instance_each_time(self):
        """Test that get_ai_client returns a new instance each call.

        Verifies that each call creates a fresh AIClient instance.
        """
        with patch("src.ai.client.settings") as mock_settings:
            mock_settings.AI_PROVIDER = "lm_studio"
            mock_settings.AI_FALLBACK_PROVIDER = "anthropic"

            from src.ai.client import get_ai_client

            client1 = get_ai_client()
            client2 = get_ai_client()

            assert client1 is not client2
