"""
FilterAgent for scoring apartment listings.

Uses AI to score listings 0-100 based on user preferences
and natural language criteria.
"""

from typing import Any

from src.ai.base import BaseAgent
from src.config import preferences
from src.database import Listing
from src.logging_config import get_logger


logger = get_logger(__name__)

# Constants
MAX_DESCRIPTION_LENGTH = 500


FILTER_SYSTEM_PROMPT = """You are an apartment scoring assistant. Your job is to analyze apartment listings and score them based on user preferences.

You must respond ONLY with valid JSON in this exact format:
{
    "score": <0-100>,
    "reasoning": "<brief explanation of the score>",
    "pros": ["<pro1>", "<pro2>", ...],
    "cons": ["<con1>", "<con2>", ...],
    "red_flags": ["<flag1>", ...]
}

Scoring guidelines:
- 90-100: Excellent match, meets all criteria, no significant issues
- 70-89: Good match, meets most criteria, minor compromises
- 50-69: Acceptable, meets basic criteria but has notable drawbacks
- 30-49: Below average, missing important features or has concerns
- 0-29: Poor match, does not meet basic criteria or has major issues

Consider these factors:
1. Price relative to size and features (value for money)
2. Location and neighborhood desirability
3. Required features present or absent
4. Red flags like ground floor, noisy street, no elevator for high floors
5. Natural language preferences from the user"""


FILTER_PROMPT_TEMPLATE = """Score this apartment listing based on the user preferences below.

## Apartment Details
- Title: {title}
- Price: €{price}/month
- Size: {size}m²
- Bedrooms: {bedrooms}
- Bathrooms: {bathrooms}
- Floor: {floor}
- Neighborhood: {neighborhood}
- Address: {address}
- Features: {features}
- Description: {description}

## User Preferences

### Criteria
- Price range: €{price_min} - €{price_max}
- Size minimum: {size_min}m²
- Bedrooms minimum: {bedrooms_min}
- Preferred neighborhoods: {neighborhoods}
- Required features: {required_features}
- Preferred features: {preferred_features}

### Natural Language Preferences
{natural_language}

Analyze this listing and provide your scoring response in JSON format."""


class FilterAgent(BaseAgent):
    """
    Agent for scoring apartment listings based on user preferences.

    Uses AI to analyze listings and return a score from 0-100 with
    detailed reasoning, pros, cons, and red flags.
    """

    def __init__(self):
        """Initialize FilterAgent."""
        super().__init__()
        self.system_prompt = FILTER_SYSTEM_PROMPT

    def execute(self, listing: Listing) -> dict[str, Any]:
        """
        Score a listing based on user preferences.

        Args:
            listing: Listing database model to score

        Returns:
            Dict with score (0-100), reasoning, pros, cons, red_flags
        """
        self.logger.info(
            "filter_agent_scoring",
            listing_id=listing.id,
            external_id=listing.external_id,
        )

        try:
            # Build prompt with listing data and preferences
            prompt = self._build_filter_prompt(listing)

            # Get AI response
            response = self.client.complete(
                prompt=prompt,
                system_prompt=self.system_prompt,
                temperature=0.0,  # Deterministic scoring
            )

            # Parse JSON response
            result = self._parse_json_response(response["content"])

            # Validate score is in range
            score = int(result.get("score", 0))
            score = max(0, min(100, score))  # Clamp to 0-100

            output = {
                "score": score,
                "reasoning": result.get("reasoning", ""),
                "pros": result.get("pros", []),
                "cons": result.get("cons", []),
                "red_flags": result.get("red_flags", []),
                "provider": response.get("provider", "unknown"),
                "tokens_in": response.get("tokens_in", 0),
                "tokens_out": response.get("tokens_out", 0),
                "cost": response.get("cost", 0.0),
            }

            self.logger.info(
                "filter_agent_scored",
                listing_id=listing.id,
                score=score,
                provider=output["provider"],
            )

            return output

        except Exception as e:
            self.logger.error(
                "filter_agent_failed",
                listing_id=listing.id,
                error=str(e),
            )
            # Return default low score on error
            return {
                "score": 0,
                "reasoning": f"Scoring failed: {e}",
                "pros": [],
                "cons": [],
                "red_flags": ["AI scoring failed"],
                "provider": "error",
                "tokens_in": 0,
                "tokens_out": 0,
                "cost": 0.0,
            }

    def _build_filter_prompt(self, listing: Listing) -> str:
        """
        Build prompt for scoring a specific listing.

        Args:
            listing: Listing to score

        Returns:
            Formatted prompt string
        """
        # Format features as string
        features_str = (
            ", ".join(f"{k}: {v}" for k, v in (listing.features or {}).items()) or "None listed"
        )

        # Get natural language preferences
        natural_lang = (
            "\n".join(f"- {pref}" for pref in preferences.natural_language_criteria)
            or "No specific preferences"
        )

        return FILTER_PROMPT_TEMPLATE.format(
            title=listing.title or "Unknown",
            price=listing.price or 0,
            size=listing.size or "Unknown",
            bedrooms=listing.bedrooms or "Unknown",
            bathrooms=listing.bathrooms or "Unknown",
            floor=listing.floor or "Unknown",
            neighborhood=listing.neighborhood or "Unknown",
            address=listing.address or "Unknown",
            features=features_str,
            description=(listing.description or "No description")[:MAX_DESCRIPTION_LENGTH],
            price_min=preferences.price_min,
            price_max=preferences.price_max,
            size_min=preferences.size_min,
            bedrooms_min=preferences.bedrooms_min,
            neighborhoods=", ".join(preferences.neighborhoods) or "Any",
            required_features=", ".join(preferences.required_features) or "None",
            preferred_features=", ".join(preferences.preferred_features) or "None",
            natural_language=natural_lang,
        )

    def score_listing(self, listing: Listing) -> dict[str, Any]:
        """
        Convenience method to score a listing.

        Args:
            listing: Listing to score

        Returns:
            Scoring result dict
        """
        return self.execute(listing)


def get_filter_agent() -> FilterAgent:
    """
    Get FilterAgent instance.

    Returns:
        FilterAgent instance
    """
    return FilterAgent()
