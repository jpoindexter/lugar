"""
Base class for AI agents.

Provides common functionality for all AI agents including
logging, error handling, and client management.
"""

from abc import ABC, abstractmethod
from typing import Any

from src.ai.client import AIClient
from src.logging_config import get_logger


logger = get_logger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for AI agents.

    All AI agents should inherit from this class and implement
    the required abstract methods.
    """

    def __init__(self):
        """Initialize agent with AI client and logger."""
        self.client = AIClient()
        self.logger = logger

    @abstractmethod
    def execute(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        """
        Execute the agent's main task.

        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Result dictionary with agent output
        """

    def _build_prompt(self, template: str, **kwargs: Any) -> str:
        """
        Build prompt from template with variable substitution.

        Args:
            template: Prompt template with placeholders
            **kwargs: Variables to substitute

        Returns:
            Formatted prompt string
        """
        return template.format(**kwargs)

    def _parse_json_response(self, content: str) -> dict[str, Any]:
        """
        Parse JSON from AI response content.

        Args:
            content: Raw AI response content

        Returns:
            Parsed JSON as dictionary

        Raises:
            ValueError: If JSON parsing fails
        """
        import json

        # Try to extract JSON from response
        content = content.strip()

        # Handle markdown code blocks
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]

        content = content.strip()

        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            self.logger.error(
                "json_parse_failed",
                content=content[:200],
                error=str(e),
            )
            raise ValueError(f"Failed to parse JSON response: {e}") from e
