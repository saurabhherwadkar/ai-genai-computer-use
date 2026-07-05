"""
Action execution module for platform-specific computer interactions.

Provides an ActionExecutor that translates Action models into real
desktop operations using pyautogui (or platform-appropriate backends).
"""

import asyncio
import platform
from datetime import datetime, timezone
from typing import Protocol

from computer_use.config.settings import get_settings
from computer_use.models.schemas import Action, ActionResult, ActionType
from computer_use.utils.logger import get_logger

logger = get_logger(__name__)


class ScreenBackend(Protocol):
    """Protocol for platform-specific screen interaction."""

    def click(self, x: int, y: int) -> None: ...
    def double_click(self, x: int, y: int) -> None: ...
    def right_click(self, x: int, y: int) -> None: ...
    def type_text(self, text: str) -> None: ...
    def press_key(self, key: str) -> None: ...
    def scroll(self, direction: str, amount: int) -> None: ...
    def move_to(self, x: int, y: int) -> None: ...
    def drag_to(self, x: int, y: int, duration_ms: int) -> None: ...
    def capture_screenshot(self) -> bytes: ...


class PyAutoGUIBackend:
    """
    Action backend using pyautogui for cross-platform desktop automation.

    Falls back gracefully if pyautogui is unavailable (e.g., headless environments).
    """

    def __init__(self) -> None:
        """Initialize pyautogui with safety settings."""
        try:
            import pyautogui
            self._gui = pyautogui
            self._gui.FAILSAFE = True
            self._gui.PAUSE = 0.1
        except ImportError:
            self._gui = None
            logger.warning("pyautogui_unavailable", msg="Running in headless mode")

    def _require_gui(self) -> None:
        if self._gui is None:
            raise RuntimeError("pyautogui not available in this environment")

    def click(self, x: int, y: int) -> None:
        self._require_gui()
        self._gui.click(x, y)

    def double_click(self, x: int, y: int) -> None:
        self._require_gui()
        self._gui.doubleClick(x, y)

    def right_click(self, x: int, y: int) -> None:
        self._require_gui()
        self._gui.rightClick(x, y)

    def type_text(self, text: str) -> None:
        self._require_gui()
        self._gui.typewrite(text, interval=0.02)

    def press_key(self, key: str) -> None:
        self._require_gui()
        self._gui.press(key)

    def scroll(self, direction: str, amount: int) -> None:
        self._require_gui()
        clicks = amount if direction in ("up", "left") else -amount
        if direction in ("up", "down"):
            self._gui.scroll(clicks)
        else:
            self._gui.hscroll(clicks)

    def move_to(self, x: int, y: int) -> None:
        self._require_gui()
        self._gui.moveTo(x, y)

    def drag_to(self, x: int, y: int, duration_ms: int) -> None:
        self._require_gui()
        self._gui.dragTo(x, y, duration=duration_ms / 1000.0)

    def capture_screenshot(self) -> bytes:
        """Capture screen as PNG bytes."""
        self._require_gui()
        import io
        img = self._gui.screenshot()
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()


class ActionExecutor:
    """
    Executes validated Action models on the desktop.

    Translates high-level Action objects into platform-specific calls,
    handles errors gracefully, and returns ActionResult with timing info.
    """

    def __init__(self, backend: ScreenBackend | None = None) -> None:
        """
        Initialize executor with a screen backend.

        Args:
            backend: Optional backend override (useful for testing).
                     Defaults to PyAutoGUIBackend.
        """
        self._backend = backend or PyAutoGUIBackend()
        self._settings = get_settings()

    async def execute(self, action: Action) -> ActionResult:
        """
        Execute a single action and return the result.

        Args:
            action: The validated action to perform.

        Returns:
            ActionResult containing success state and optional screenshot.
        """
        try:
            await self._dispatch(action)
            # Brief pause for the UI to settle
            await asyncio.sleep(0.05)
            return ActionResult(
                action=action,
                success=True,
                timestamp=datetime.now(timezone.utc),
            )
        except Exception as e:
            logger.error("action_execution_failed", error=str(e), action_type=action.action_type.value)
            return ActionResult(
                action=action,
                success=False,
                error=str(e),
                timestamp=datetime.now(timezone.utc),
            )

    async def _dispatch(self, action: Action) -> None:
        """Route action to the appropriate backend method."""
        match action.action_type:
            case ActionType.CLICK:
                self._backend.click(action.x, action.y)
            case ActionType.DOUBLE_CLICK:
                self._backend.double_click(action.x, action.y)
            case ActionType.RIGHT_CLICK:
                self._backend.right_click(action.x, action.y)
            case ActionType.TYPE:
                self._backend.type_text(action.text or "")
            case ActionType.KEY:
                self._backend.press_key(action.text or "")
            case ActionType.SCROLL:
                self._backend.scroll(action.scroll_direction or "down", action.scroll_amount)
            case ActionType.MOVE:
                self._backend.move_to(action.x, action.y)
            case ActionType.DRAG:
                self._backend.drag_to(action.x, action.y, action.duration_ms)
            case ActionType.SCREENSHOT:
                pass  # No-op; screenshot capture is handled by the pipeline
            case ActionType.WAIT:
                await asyncio.sleep(action.duration_ms / 1000.0)
            case _:
                raise ValueError(f"Unsupported action type: {action.action_type}")

    async def capture_screen(self) -> str:
        """
        Capture current screen as base64 PNG.

        Returns:
            Base64-encoded PNG string.
        """
        import base64
        raw = self._backend.capture_screenshot()
        return base64.b64encode(raw).decode("utf-8")
