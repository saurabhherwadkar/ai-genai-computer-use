"""
Automation pipeline orchestrating the screenshot→analysis→action loop.

Coordinates the Computer Use client, security validation, and action
execution in a controlled loop until the task completes or limits are reached.
"""

import asyncio
import uuid
from datetime import datetime, timezone

from computer_use.client.anthropic_client import ComputerUseClient
from computer_use.config.settings import get_settings
from computer_use.models.schemas import ActionResult, ActionType, AutomationSession, AutomationTask
from computer_use.security.validator import ActionValidator, InjectionDetector
from computer_use.utils.logger import get_logger

logger = get_logger(__name__)


class AutomationPipeline:
    """
    Orchestrates the complete automation loop.

    Repeatedly: take screenshot → send to Claude → validate action →
    execute action → repeat until done or limits reached.
    """

    def __init__(self) -> None:
        """Initialize pipeline components."""
        self._settings = get_settings()
        self._client = ComputerUseClient()
        self._validator = ActionValidator()
        self._injection_detector = InjectionDetector()

    async def execute_task(self, task: AutomationTask) -> AutomationSession:
        """
        Execute a complete automation task.

        Args:
            task: The task to automate.

        Returns:
            AutomationSession with full execution history.
        """
        # Create session
        session = AutomationSession(
            session_id=str(uuid.uuid4())[:8],
            task=task,
            status="running",
            started_at=datetime.now(timezone.utc),
        )

        logger.info("pipeline_started", session_id=session.session_id, task=task.description)

        try:
            # Main automation loop
            for step in range(task.max_steps):
                # Get current screenshot (simulated - in production this captures the screen)
                screenshot_b64 = await self._capture_screenshot()

                # Ask Claude for the next action
                response = await self._client.get_next_action(
                    task_description=task.description,
                    screenshot_base64=screenshot_b64,
                )

                action = response["action"]
                reasoning = response["reasoning"]

                # Security check: injection detection on reasoning
                is_safe, reason = self._injection_detector.check_screenshot_context(reasoning)
                if not is_safe:
                    logger.warning("injection_blocked", reason=reason, step=step)
                    session.status = "aborted"
                    session.error = f"Security: {reason}"
                    break

                # Security check: validate the action
                is_allowed, reason = self._validator.validate(action)
                if not is_allowed:
                    logger.warning("action_blocked", reason=reason, step=step)
                    result = ActionResult(action=action, success=False, error=f"Blocked: {reason}")
                    session.actions.append(result)
                    continue

                # Check if task is complete (WAIT with 0 duration = done signal)
                if action.action_type == ActionType.WAIT and action.duration_ms == 0:
                    session.status = "completed"
                    session.result = reasoning
                    break

                # Execute the action (simulated)
                result = await self._execute_action(action)
                session.actions.append(result)

                # Delay between actions for safety
                await asyncio.sleep(self._settings.computer_use.action_delay_ms / 1000.0)

            # If we exhausted steps without completing
            if session.status == "running":
                session.status = "completed"
                session.result = "Max steps reached"

        except Exception as e:
            logger.error("pipeline_failed", error=str(e), session_id=session.session_id)
            session.status = "failed"
            session.error = str(e)

        session.completed_at = datetime.now(timezone.utc)
        logger.info(
            "pipeline_finished",
            session_id=session.session_id,
            status=session.status,
            steps=len(session.actions),
        )
        return session

    async def _capture_screenshot(self) -> str:
        """
        Capture current screen state as base64 PNG.

        Returns:
            Base64-encoded screenshot string.
        """
        # In production, this would use platform-specific screen capture
        # (e.g., Pillow's ImageGrab, pyautogui, or X11 tools in Docker)
        # Here we return a placeholder for the API structure
        return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

    async def _execute_action(self, action) -> ActionResult:
        """
        Execute a single action on the computer.

        Args:
            action: The validated action to perform.

        Returns:
            ActionResult with execution outcome.
        """
        # In production, this uses pyautogui or platform APIs
        # Here we simulate successful execution
        logger.debug(
            "action_executed",
            type=action.action_type.value,
            x=action.x,
            y=action.y,
            text=action.text[:20] if action.text else None,
        )
        return ActionResult(
            action=action,
            success=True,
            timestamp=datetime.now(timezone.utc),
        )
