"""Pydantic schemas for Computer Use actions, sessions, and tasks."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Types of computer actions that can be performed."""

    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    RIGHT_CLICK = "right_click"
    TYPE = "type"
    KEY = "key"
    SCROLL = "scroll"
    SCREENSHOT = "screenshot"
    MOVE = "move"
    DRAG = "drag"
    WAIT = "wait"


class Action(BaseModel):
    """A single computer action to execute."""

    action_type: ActionType = Field(description="Type of action")
    x: int | None = Field(default=None, description="X coordinate")
    y: int | None = Field(default=None, description="Y coordinate")
    text: str | None = Field(default=None, description="Text to type or key to press")
    duration_ms: int = Field(default=0, description="Duration for waits/drags")
    scroll_direction: str | None = Field(default=None, description="up/down/left/right")
    scroll_amount: int = Field(default=3, description="Scroll distance")


class ActionResult(BaseModel):
    """Result of executing an action."""

    action: Action = Field(description="The action that was executed")
    success: bool = Field(default=True)
    screenshot_base64: str | None = Field(default=None, description="Screenshot after action")
    error: str | None = Field(default=None)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AutomationTask(BaseModel):
    """Definition of an automation task to execute."""

    task_id: str = Field(description="Unique task ID")
    description: str = Field(description="What the automation should do")
    url: str | None = Field(default=None, description="Starting URL if web-based")
    max_steps: int = Field(default=20, description="Maximum steps allowed")
    timeout_seconds: int = Field(default=120)


class AutomationSession(BaseModel):
    """Tracks a complete automation session."""

    session_id: str = Field(description="Unique session ID")
    task: AutomationTask = Field(description="The task being executed")
    status: str = Field(default="running", description="running/completed/failed/aborted")
    actions: list[ActionResult] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = Field(default=None)
    result: str = Field(default="", description="Final result/summary")
    error: str | None = Field(default=None)
