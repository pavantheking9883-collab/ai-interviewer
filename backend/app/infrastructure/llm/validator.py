"""
Response Validator - Component 8

Validates LLM responses for quality, safety, and correctness.
Multi-layer validation including schema, content, and hallucination checks.
"""

import logging
import re
from dataclasses import dataclass
from typing import List

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Validation result."""
    is_valid: bool = True
    reason: str = ""
    errors: List[str] = None


class ResponseValidator:
    """Validates LLM responses."""

    def __init__(
        self,
        min_length: int = 10,
        max_length: int = 5000,
    ):
        """Initialize validator."""
        self.min_length = min_length
        self.max_length = max_length

    async def validate(self, response: str) -> ValidationResult:
        """
        Validate response text.

        Args:
            response: Response text from LLM

        Returns:
            ValidationResult
        """
        errors = []

        # 1. Check empty
        if not response or not response.strip():
            return ValidationResult(
                is_valid=False,
                reason="Empty response",
            )

        # 2. Check length
        if len(response) < self.min_length:
            errors.append(f"Response too short ({len(response)} < {self.min_length})")

        if len(response) > self.max_length:
            errors.append(f"Response too long ({len(response)} > {self.max_length})")

        # 3. Check for common hallucinations
        hallucination_markers = [
            "I don't have access to",
            "I cannot access",
            "I'm not able to",
            "as an AI",
            "I apologize",
            "My training data",
        ]

        for marker in hallucination_markers:
            if marker.lower() in response.lower():
                errors.append(f"Potential hallucination marker: '{marker}'")

        # 4. Check for empty brackets/parentheses
        if re.search(r'\[\s*\]|\{\s*\}|\(\s*\)', response):
            errors.append("Found empty brackets/parentheses")

        # 5. Check JSON if present
        if response.startswith('{') or response.startswith('['):
            try:
                import json
                json.loads(response)
            except json.JSONDecodeError as e:
                errors.append(f"Invalid JSON: {e}")

        if errors:
            logger.warning(f"Validation errors: {errors}")
            return ValidationResult(
                is_valid=len(errors) == 0,
                reason=errors[0] if errors else "",
                errors=errors,
            )

        return ValidationResult(is_valid=True, errors=[])
