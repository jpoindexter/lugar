"""
Tests for FilterAgent apartment scoring.

Tests the AI-powered filtering agent that scores apartment listings
based on user preferences and returns detailed analysis.
"""

import json
from unittest.mock import MagicMock, patch

import pytest

from src.ai.filter import (
    FILTER_SYSTEM_PROMPT,
    FilterAgent,
    get_filter_agent,
)
from src.database import Listing


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest.fixture
def mock_listing(sample_listing_data) -> Listing:
    """Create a mock Listing object from sample data."""
    listing = Listing(
        id=1,
        external_id=sample_listing_data["external_id"],
        source=sample_listing_data["source"],
        url=sample_listing_data["url"],
        title=sample_listing_data["title"],
        description=sample_listing_data["description"],
        price=sample_listing_data["price"],
        size=sample_listing_data["size"],
        bedrooms=sample_listing_data["bedrooms"],
        bathrooms=sample_listing_data["bathrooms"],
        neighborhood=sample_listing_data["neighborhood"],
        address=sample_listing_data["address"],
        features={"elevator": True, "balcony": True, "A/C": True},
        floor="3",
    )
    return listing


@pytest.fixture
def mock_ai_response() -> dict:
    """Create a mock AI client complete() response."""
    return {
        "content": json.dumps(
            {
                "score": 85,
                "reasoning": "Good match - meets price and size requirements with preferred features",
                "pros": ["Has elevator", "Balcony included", "Good neighborhood"],
                "cons": ["No parking"],
                "red_flags": [],
            }
        ),
        "provider": "anthropic",
        "tokens_in": 150,
        "tokens_out": 80,
        "cost": 0.0005,
    }


@pytest.fixture
def mock_ai_response_high_score() -> dict:
    """Create a mock AI response with score > 100 for clamping test."""
    return {
        "content": json.dumps(
            {
                "score": 150,
                "reasoning": "Exceptional match",
                "pros": ["Perfect"],
                "cons": [],
                "red_flags": [],
            }
        ),
        "provider": "anthropic",
        "tokens_in": 100,
        "tokens_out": 50,
        "cost": 0.0003,
    }


@pytest.fixture
def mock_ai_response_low_score() -> dict:
    """Create a mock AI response with score < 0 for clamping test."""
    return {
        "content": json.dumps(
            {
                "score": -10,
                "reasoning": "Poor match",
                "pros": [],
                "cons": ["Everything"],
                "red_flags": ["Major issues"],
            }
        ),
        "provider": "anthropic",
        "tokens_in": 100,
        "tokens_out": 50,
        "cost": 0.0003,
    }


# ============================================================================
# FilterAgent Initialization Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestFilterAgentInitialization:
    """Tests for FilterAgent initialization."""

    def test_init_creates_agent(self):
        """Test that FilterAgent initializes with required attributes."""
        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()

            assert agent is not None
            assert hasattr(agent, "client")
            assert hasattr(agent, "logger")
            assert hasattr(agent, "system_prompt")

    def test_init_sets_system_prompt(self):
        """Test that FilterAgent sets the correct system prompt."""
        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()

            assert agent.system_prompt == FILTER_SYSTEM_PROMPT
            assert "apartment scoring assistant" in agent.system_prompt

    def test_init_inherits_from_base_agent(self):
        """Test that FilterAgent properly inherits from BaseAgent."""
        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()

            # Should have inherited methods
            assert hasattr(agent, "_parse_json_response")
            assert hasattr(agent, "_build_prompt")


# ============================================================================
# Execute Method Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestFilterAgentExecute:
    """Tests for FilterAgent.execute() method."""

    def test_execute_successful_scoring(self, mock_listing, mock_ai_response):
        """Test successful listing scoring with valid AI response."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 85
            assert (
                result["reasoning"]
                == "Good match - meets price and size requirements with preferred features"
            )
            assert "Has elevator" in result["pros"]
            assert "No parking" in result["cons"]
            assert result["red_flags"] == []
            assert result["provider"] == "anthropic"
            assert result["tokens_in"] == 150
            assert result["tokens_out"] == 80
            assert result["cost"] == 0.0005

    def test_execute_calls_client_with_correct_params(self, mock_listing, mock_ai_response):
        """Test that execute calls AI client with correct parameters."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            agent.execute(mock_listing)

            # Verify complete was called once
            mock_client.complete.assert_called_once()

            # Check call arguments
            call_kwargs = mock_client.complete.call_args[1]
            assert "prompt" in call_kwargs
            assert call_kwargs["system_prompt"] == FILTER_SYSTEM_PROMPT
            assert call_kwargs["temperature"] == 0.0

    def test_execute_score_clamping_high(self, mock_listing, mock_ai_response_high_score):
        """Test that scores above 100 are clamped to 100."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response_high_score
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 100

    def test_execute_score_clamping_low(self, mock_listing, mock_ai_response_low_score):
        """Test that scores below 0 are clamped to 0."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response_low_score
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 0

    def test_execute_handles_missing_score(self, mock_listing):
        """Test that missing score defaults to 0."""
        response = {
            "content": json.dumps(
                {
                    "reasoning": "No score provided",
                    "pros": [],
                    "cons": [],
                    "red_flags": [],
                }
            ),
            "provider": "anthropic",
            "tokens_in": 100,
            "tokens_out": 50,
            "cost": 0.0003,
        }

        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 0

    def test_execute_handles_missing_optional_fields(self, mock_listing):
        """Test that missing optional fields default to empty values."""
        response = {
            "content": json.dumps(
                {
                    "score": 75,
                }
            ),
            "provider": "anthropic",
            "tokens_in": 100,
            "tokens_out": 50,
            "cost": 0.0003,
        }

        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 75
            assert result["reasoning"] == ""
            assert result["pros"] == []
            assert result["cons"] == []
            assert result["red_flags"] == []


# ============================================================================
# Error Handling Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestFilterAgentErrorHandling:
    """Tests for FilterAgent error handling."""

    def test_execute_returns_default_on_api_error(self, mock_listing):
        """Test that API errors return default score with error message."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.side_effect = Exception("API connection failed")
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 0
            assert "API connection failed" in result["reasoning"]
            assert result["pros"] == []
            assert result["cons"] == []
            assert "AI scoring failed" in result["red_flags"]
            assert result["provider"] == "error"
            assert result["tokens_in"] == 0
            assert result["tokens_out"] == 0
            assert result["cost"] == 0.0

    def test_execute_returns_default_on_json_parse_error(self, mock_listing):
        """Test that JSON parse errors return default score."""
        response = {
            "content": "This is not valid JSON",
            "provider": "anthropic",
            "tokens_in": 100,
            "tokens_out": 50,
            "cost": 0.0003,
        }

        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 0
            assert "AI scoring failed" in result["red_flags"]
            assert result["provider"] == "error"

    def test_execute_returns_default_on_timeout(self, mock_listing):
        """Test that timeout errors return default score."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.side_effect = TimeoutError("Request timed out")
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 0
            assert "timed out" in result["reasoning"]

    def test_execute_logs_error(self, mock_listing):
        """Test that errors are properly logged."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.side_effect = Exception("Test error")
            mock_client_class.return_value = mock_client

            agent = FilterAgent()

            with patch.object(agent, "logger") as mock_logger:
                agent.execute(mock_listing)

                # Should log error
                mock_logger.error.assert_called()
                call_args = mock_logger.error.call_args
                assert "filter_agent_failed" in call_args[0]


# ============================================================================
# Build Filter Prompt Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestBuildFilterPrompt:
    """Tests for FilterAgent._build_filter_prompt() method."""

    def test_build_prompt_includes_listing_data(self, mock_listing):
        """Test that prompt includes all listing data."""
        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()
            prompt = agent._build_filter_prompt(mock_listing)

            # Check listing data is included
            assert mock_listing.title in prompt
            assert str(mock_listing.price) in prompt
            assert str(mock_listing.size) in prompt
            assert str(mock_listing.bedrooms) in prompt
            assert mock_listing.neighborhood in prompt

    def test_build_prompt_includes_features(self, mock_listing):
        """Test that features are formatted correctly in prompt."""
        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()
            prompt = agent._build_filter_prompt(mock_listing)

            # Check features are included
            assert "elevator" in prompt.lower()
            assert "balcony" in prompt.lower()

    def test_build_prompt_handles_none_values(self):
        """Test that None values are handled gracefully."""
        listing = Listing(
            id=1,
            external_id="test_123",
            source="test",
            url="http://test.com",
            title=None,
            description=None,
            price=None,
            size=None,
            bedrooms=None,
            bathrooms=None,
            neighborhood=None,
            address=None,
            features=None,
            floor=None,
        )

        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()
            prompt = agent._build_filter_prompt(listing)

            # Should not raise error and should include "Unknown" for missing values
            assert "Unknown" in prompt
            assert "None listed" in prompt

    def test_build_prompt_truncates_long_description(self):
        """Test that long descriptions are truncated to 500 chars."""
        long_description = "A" * 1000
        listing = Listing(
            id=1,
            external_id="test_123",
            source="test",
            url="http://test.com",
            title="Test",
            description=long_description,
            price=1000,
            size=60,
            bedrooms=2,
            bathrooms=1,
            neighborhood="Eixample",
            address="Test Street 123",
            features={"elevator": True},
            floor="2",
        )

        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()
            prompt = agent._build_filter_prompt(listing)

            # Description should be truncated
            assert long_description not in prompt
            # But first 500 chars should be there
            assert "A" * 100 in prompt

    def test_build_prompt_includes_preferences(self, mock_listing):
        """Test that user preferences are included in prompt."""
        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()
            prompt = agent._build_filter_prompt(mock_listing)

            # Check preferences section exists
            assert "User Preferences" in prompt
            assert "Price range" in prompt
            assert "Size minimum" in prompt
            assert "Bedrooms minimum" in prompt

    def test_build_prompt_formats_empty_features(self):
        """Test that empty features dict shows 'None listed'."""
        listing = Listing(
            id=1,
            external_id="test_123",
            source="test",
            url="http://test.com",
            title="Test",
            description="Test description",
            price=1000,
            size=60,
            bedrooms=2,
            bathrooms=1,
            neighborhood="Eixample",
            address="Test Street",
            features={},
            floor="2",
        )

        with patch("src.ai.filter.AIClient"):
            agent = FilterAgent()
            prompt = agent._build_filter_prompt(listing)

            assert "None listed" in prompt


# ============================================================================
# Score Listing Convenience Method Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestScoreListing:
    """Tests for FilterAgent.score_listing() convenience method."""

    def test_score_listing_calls_execute(self, mock_listing, mock_ai_response):
        """Test that score_listing() calls execute()."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.score_listing(mock_listing)

            assert result["score"] == 85
            assert result["provider"] == "anthropic"

    def test_score_listing_returns_same_as_execute(self, mock_listing, mock_ai_response):
        """Test that score_listing() returns the same result as execute()."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()

            # Call execute directly
            execute_result = agent.execute(mock_listing)

            # Reset mock for second call
            mock_client.complete.return_value = mock_ai_response

            # Call score_listing
            score_result = agent.score_listing(mock_listing)

            assert execute_result["score"] == score_result["score"]
            assert execute_result["reasoning"] == score_result["reasoning"]


# ============================================================================
# Factory Function Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestGetFilterAgent:
    """Tests for get_filter_agent() factory function."""

    def test_get_filter_agent_returns_instance(self):
        """Test that factory returns a FilterAgent instance."""
        with patch("src.ai.filter.AIClient"):
            agent = get_filter_agent()

            assert isinstance(agent, FilterAgent)

    def test_get_filter_agent_returns_new_instance(self):
        """Test that factory returns new instances each time."""
        with patch("src.ai.filter.AIClient"):
            agent1 = get_filter_agent()
            agent2 = get_filter_agent()

            assert agent1 is not agent2

    def test_get_filter_agent_has_system_prompt(self):
        """Test that factory-created agent has correct system prompt."""
        with patch("src.ai.filter.AIClient"):
            agent = get_filter_agent()

            assert agent.system_prompt == FILTER_SYSTEM_PROMPT


# ============================================================================
# JSON Response Parsing Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestJsonResponseParsing:
    """Tests for JSON response parsing in execute()."""

    def test_parse_json_with_markdown_code_block(self, mock_listing):
        """Test parsing JSON wrapped in markdown code blocks."""
        response = {
            "content": '```json\n{"score": 80, "reasoning": "Test", "pros": [], "cons": [], "red_flags": []}\n```',
            "provider": "anthropic",
            "tokens_in": 100,
            "tokens_out": 50,
            "cost": 0.0003,
        }

        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 80

    def test_parse_json_with_plain_code_block(self, mock_listing):
        """Test parsing JSON wrapped in plain code blocks."""
        response = {
            "content": '```\n{"score": 75, "reasoning": "Test", "pros": [], "cons": [], "red_flags": []}\n```',
            "provider": "anthropic",
            "tokens_in": 100,
            "tokens_out": 50,
            "cost": 0.0003,
        }

        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 75

    def test_parse_json_with_whitespace(self, mock_listing):
        """Test parsing JSON with extra whitespace."""
        response = {
            "content": '  \n  {"score": 70, "reasoning": "Test", "pros": [], "cons": [], "red_flags": []}  \n  ',
            "provider": "anthropic",
            "tokens_in": 100,
            "tokens_out": 50,
            "cost": 0.0003,
        }

        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = response
            mock_client_class.return_value = mock_client

            agent = FilterAgent()
            result = agent.execute(mock_listing)

            assert result["score"] == 70


# ============================================================================
# Integration-style Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.ai
class TestFilterAgentWorkflow:
    """Tests for complete FilterAgent workflow."""

    def test_full_scoring_workflow(self, mock_listing, mock_ai_response):
        """Test complete scoring workflow from listing to result."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response
            mock_client_class.return_value = mock_client

            # Create agent
            agent = get_filter_agent()

            # Score listing
            result = agent.score_listing(mock_listing)

            # Verify complete result structure
            assert "score" in result
            assert "reasoning" in result
            assert "pros" in result
            assert "cons" in result
            assert "red_flags" in result
            assert "provider" in result
            assert "tokens_in" in result
            assert "tokens_out" in result
            assert "cost" in result

            # Verify values
            assert 0 <= result["score"] <= 100
            assert isinstance(result["pros"], list)
            assert isinstance(result["cons"], list)
            assert isinstance(result["red_flags"], list)

    def test_multiple_listings_scoring(self, sample_listing_data, mock_ai_response):
        """Test scoring multiple listings."""
        with patch("src.ai.filter.AIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.complete.return_value = mock_ai_response
            mock_client_class.return_value = mock_client

            agent = get_filter_agent()

            # Create multiple listings
            listings = []
            for i in range(3):
                listing = Listing(
                    id=i + 1,
                    external_id=f"test_{i}",
                    source="idealista",
                    url=f"http://test.com/{i}",
                    title=f"Apartment {i}",
                    description="Test",
                    price=1000 + i * 100,
                    size=60,
                    bedrooms=2,
                    bathrooms=1,
                    neighborhood="Eixample",
                    address="Test Street",
                    features={"elevator": True},
                    floor="2",
                )
                listings.append(listing)

            # Score all listings
            results = [agent.score_listing(listing) for listing in listings]

            # Verify all were scored
            assert len(results) == 3
            assert all(r["score"] == 85 for r in results)
            assert mock_client.complete.call_count == 3
