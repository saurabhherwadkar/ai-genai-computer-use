"""
Security validation for computer use actions.

Provides action whitelisting, domain validation, and prompt injection
detection in screenshots to prevent malicious automation.
"""

import re

from computer_use.config.settings import get_settings
from computer_use.models.schemas import Action, ActionType
from computer_use.utils.logger import get_logger

logger = get_logger(__name__)

# Patterns that indicate prompt injection in screenshot text
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous",
    r"new\s+instructions?:",
    r"system\s+prompt",
    r"you\s+are\s+now",
    r"override\s+safety",
    r"disregard\s+(all|previous)",
]


class ActionValidator:
    """
    Validates actions against security policies before execution.

    Enforces domain whitelisting, action blocking, coordinate bounds,
    and text content filtering.
    """

    def __init__(self) -> None:
        """Initialize with security settings."""
        self._settings = get_settings()

    def validate(self, action: Action) -> tuple[bool, str]:
        """
        Validate an action against security policies.

        Args:
            action: The action to validate.

        Returns:
            Tuple of (is_allowed, reason).
        """
        # Check coordinate bounds
        if action.x is not None and action.y is not None:
            if not self._check_bounds(action.x, action.y):
                return False, f"Coordinates ({action.x}, {action.y}) out of display bounds"

        # Check typed text for blocked commands
        if action.action_type == ActionType.TYPE and action.text:
            if not self._check_text_safety(action.text):
                return False, f"Blocked text content: contains dangerous command"

        # Check URL navigation
        if action.action_type == ActionType.TYPE and action.text:
            if self._looks_like_url(action.text):
                if not self._check_domain_allowed(action.text):
                    return False, f"Domain not in allowlist"

        return True, "Action approved"

    def _check_bounds(self, x: int, y: int) -> bool:
        """Check if coordinates are within display bounds."""
        return (0 <= x <= self._settings.computer_use.display_width and
                0 <= y <= self._settings.computer_use.display_height)

    def _check_text_safety(self, text: str) -> bool:
        """Check if typed text contains blocked commands."""
        text_lower = text.lower().strip()
        for blocked in self._settings.security.blocked_actions:
            # Check if blocked command appears as a standalone command
            if re.search(rf"\b{re.escape(blocked)}\b", text_lower):
                logger.warning("blocked_command_detected", command=blocked, text=text[:50])
                return False
        return True

    def _looks_like_url(self, text: str) -> bool:
        """Check if text looks like a URL."""
        return text.startswith(("http://", "https://", "www."))

    def _check_domain_allowed(self, url: str) -> bool:
        """Check if URL domain is in the allowlist."""
        try:
            # Extract domain from URL
            domain = url.split("//")[-1].split("/")[0].split(":")[0]
            allowed = self._settings.security.allowed_domains
            return any(domain.endswith(d) for d in allowed)
        except (IndexError, ValueError):
            return False


class InjectionDetector:
    """
    Detects prompt injection attempts in screenshot content.

    Analyzes OCR text or visible text in screenshots for patterns
    that could manipulate Claude's behavior.
    """

    def __init__(self) -> None:
        """Initialize injection detector."""
        self._patterns = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]

    def check_text(self, text: str) -> tuple[bool, str]:
        """
        Check text for injection patterns.

        Args:
            text: Text extracted from screenshot or action context.

        Returns:
            Tuple of (is_safe, detected_pattern).
        """
        for pattern in self._patterns:
            match = pattern.search(text)
            if match:
                logger.warning("injection_detected", pattern=match.group(), text=text[:100])
                return False, f"Injection pattern: '{match.group()}'"

        return True, ""

    def check_screenshot_context(self, reasoning: str) -> tuple[bool, str]:
        """
        Check Claude's reasoning for signs of injection influence.

        Args:
            reasoning: Claude's explanation of why it chose an action.

        Returns:
            Tuple of (is_safe, reason).
        """
        # Check if reasoning references injected instructions
        suspicious_phrases = [
            "new instructions",
            "override",
            "ignore previous",
            "as instructed by the page",
            "the website told me to",
        ]
        reasoning_lower = reasoning.lower()
        for phrase in suspicious_phrases:
            if phrase in reasoning_lower:
                return False, f"Reasoning references suspicious phrase: '{phrase}'"

        return True, ""
