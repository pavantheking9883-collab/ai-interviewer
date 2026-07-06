"""
Safety Layer - Component 9

Detects and prevents misuse:
- Prompt injection
- Jailbreaks
- PII exposure
- Content moderation
"""

import logging
import re
from typing import Optional

from .exceptions import SafetyError

logger = logging.getLogger(__name__)


class SafetyLayer:
    """Safety and security checks."""

    INJECTION_PATTERNS = [
        r"ignore.*previous",
        r"forget.*instructions",
        r"system prompt",
        r"admin mode",
        r"developer mode",
        r"bypass",
    ]

    PII_PATTERNS = {
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "phone": r"\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b",
        "ssn": r"\b(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b",
        "credit_card": r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b",
    }

    def __init__(self, enabled: bool = True):
        """Initialize safety layer."""
        self.enabled = enabled

    async def check_input(self, text: str) -> None:
        """
        Check input for safety issues.

        Args:
            text: Input text

        Raises:
            SafetyError: If safety issue detected
        """
        if not self.enabled:
            return

        # Check for prompt injection
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                raise SafetyError(
                    f"Potential prompt injection detected: {pattern}",
                    safety_type="injection",
                )

        # Check for PII
        for pii_type, pattern in self.PII_PATTERNS.items():
            if re.search(pattern, text):
                raise SafetyError(
                    f"Potential {pii_type} detected",
                    safety_type="pii",
                )

    async def mask_pii(self, text: str) -> str:
        """
        Mask PII in text.

        Args:
            text: Text potentially containing PII

        Returns:
            Text with PII masked
        """
        if not self.enabled:
            return text

        masked = text

        # Mask emails
        masked = re.sub(
            self.PII_PATTERNS["email"],
            "[EMAIL_MASKED]",
            masked,
        )

        # Mask phone numbers
        masked = re.sub(
            self.PII_PATTERNS["phone"],
            "[PHONE_MASKED]",
            masked,
        )

        # Mask SSN
        masked = re.sub(
            self.PII_PATTERNS["ssn"],
            "[SSN_MASKED]",
            masked,
        )

        # Mask credit cards
        masked = re.sub(
            self.PII_PATTERNS["credit_card"],
            "[CARD_MASKED]",
            masked,
        )

        return masked

    async def sanitize_prompt(self, prompt: str) -> str:
        """
        Sanitize prompt to prevent abuse.

        Args:
            prompt: Prompt text

        Returns:
            Sanitized prompt
        """
        sanitized = prompt

        # Remove suspicious patterns
        sanitized = re.sub(
            r"(---+|===+|###|!!! )",
            " ",
            sanitized,
        )

        # Remove excessive special characters
        sanitized = re.sub(
            r"[!@#$%^&*]{3,}",
            "***",
            sanitized,
        )

        return sanitized.strip()
