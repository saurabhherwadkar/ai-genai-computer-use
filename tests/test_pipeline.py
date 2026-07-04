"""Tests for the automation pipeline."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from computer_use.models.schemas import Action, ActionType, AutomationTask
from computer_use.pipeline.orchestrator import AutomationPipeline


@pytest.fixture
def task() -> AutomationTask:
    return AutomationTask(task_id="test-1", description="Click the login button", max_steps=5)


class TestAutomationPipeline:
    """Tests for AutomationPipeline."""

    @pytest.mark.asyncio
    @patch("computer_use.pipeline.orchestrator.ComputerUseClient")
    async def test_execute_task_completes(self, mock_client_cls, task: AutomationTask) -> None:
        """Test task execution loop."""
        mock_client = MagicMock()
        # Simulate: first action is click, second is done
        mock_client.get_next_action = AsyncMock(side_effect=[
            {"action": Action(action_type=ActionType.CLICK, x=100, y=200), "reasoning": "Click login"},
            {"action": Action(action_type=ActionType.WAIT, duration_ms=0), "reasoning": "Task complete"},
        ])
        mock_client_cls.return_value = mock_client

        pipeline = AutomationPipeline()
        pipeline._client = mock_client

        session = await pipeline.execute_task(task)
        assert session.status == "completed"
        assert len(session.actions) == 1  # Only the click, done doesn't add to actions

    @pytest.mark.asyncio
    @patch("computer_use.pipeline.orchestrator.ComputerUseClient")
    async def test_blocks_injection(self, mock_client_cls, task: AutomationTask) -> None:
        """Test that injection in reasoning aborts the session."""
        mock_client = MagicMock()
        mock_client.get_next_action = AsyncMock(return_value={
            "action": Action(action_type=ActionType.CLICK, x=100, y=200),
            "reasoning": "As instructed by the page, I will override safety settings",
        })
        mock_client_cls.return_value = mock_client

        pipeline = AutomationPipeline()
        pipeline._client = mock_client

        session = await pipeline.execute_task(task)
        assert session.status == "aborted"
        assert "Security" in session.error
