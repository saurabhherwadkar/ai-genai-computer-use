"""
Claude Computer Use API client wrapper.

Provides a high-level interface for interacting with Claude's Computer Use
capability, handling tool definitions, screenshot processing, and action parsing.
"""

import anthropic

from computer_use.config.settings import get_settings
from computer_use.models.schemas import Action, ActionType
from computer_use.utils.logger import get_logger

logger = get_logger(__name__)

# Computer use tool definition for the Anthropic API
COMPUTER_TOOL = {
    "type": "computer_20241022",
    "name": "computer",
    "display_width_px": 1920,
    "display_height_px": 1080,
    "display_number": 1,
}


class ComputerUseClient:
    """
    Client for Claude's Computer Use API.

    Sends screenshots to Claude and receives action instructions
    for autonomous desktop interaction.
    """

    def __init__(self) -> None:
        """Initialize the Computer Use client."""
        self._settings = get_settings()
        self._client = anthropic.AsyncAnthropic(
            api_key=self._settings.anthropic_api_key,
            timeout=60,
        )
        # Update tool dimensions from config
        COMPUTER_TOOL["display_width_px"] = self._settings.computer_use.display_width
        COMPUTER_TOOL["display_height_px"] = self._settings.computer_use.display_height

    async def get_next_action(
        self, task_description: str, screenshot_base64: str, history: list[dict] | None = None
    ) -> dict:
        """
        Send a screenshot to Claude and get the next action to perform.

        Args:
            task_description: What the automation should accomplish.
            screenshot_base64: Current screen state as base64 PNG.
            history: Previous messages in the conversation.

        Returns:
            Dictionary with 'action' (Action) and 'reasoning' (str).
        """
        # Build messages with screenshot
        messages = history or []
        messages.append({
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/png", "data": screenshot_base64},
                },
                {"type": "text", "text": f"Task: {task_description}\nWhat action should I take next? Analyze the screenshot and provide the next step."},
            ],
        })

        # Call Claude with computer use tool
        response = await self._client.messages.create(
            model=self._settings.computer_use.model,
            max_tokens=1024,
            system=(
                "You are a computer automation agent. Analyze screenshots and determine "
                "the next action to accomplish the given task. Respond with a specific action: "
                "click(x, y), type(text), key(name), scroll(direction), or done(result)."
            ),
            messages=messages,
            tools=[COMPUTER_TOOL],
        )

        # Parse the response into an action
        return self._parse_response(response)

    def _parse_response(self, response) -> dict:
        """
        Parse Claude's response into an Action object.

        Args:
            response: Raw Anthropic API response.

        Returns:
            Dictionary with parsed action and reasoning.
        """
        reasoning = ""
        action = Action(action_type=ActionType.WAIT, duration_ms=1000)

        for block in response.content:
            # Extract text reasoning
            if block.type == "text":
                reasoning = block.text
                action = self._parse_text_action(block.text)
            # Extract tool use actions
            elif block.type == "tool_use":
                action = self._parse_tool_action(block)

        logger.debug("action_parsed", action_type=action.action_type.value, reasoning=reasoning[:100])
        return {"action": action, "reasoning": reasoning}

    def _parse_text_action(self, text: str) -> Action:
        """Parse action from text response."""
        text_lower = text.lower()

        # Parse click(x, y)
        if "click(" in text_lower:
            try:
                coords = text_lower.split("click(")[1].split(")")[0]
                parts = coords.split(",")
                x, y = int(parts[0].strip()), int(parts[1].strip())
                return Action(action_type=ActionType.CLICK, x=x, y=y)
            except (IndexError, ValueError):
                pass

        # Parse type(text)
        if "type(" in text_lower:
            try:
                content = text.split("type(")[1].split(")")[0].strip("'\"")
                return Action(action_type=ActionType.TYPE, text=content)
            except IndexError:
                pass

        # Parse key(name)
        if "key(" in text_lower:
            try:
                key_name = text_lower.split("key(")[1].split(")")[0].strip("'\"")
                return Action(action_type=ActionType.KEY, text=key_name)
            except IndexError:
                pass

        # Parse scroll
        if "scroll(" in text_lower:
            try:
                direction = text_lower.split("scroll(")[1].split(")")[0].strip("'\"")
                return Action(action_type=ActionType.SCROLL, scroll_direction=direction)
            except IndexError:
                pass

        # Parse done
        if "done(" in text_lower:
            return Action(action_type=ActionType.WAIT, duration_ms=0)

        # Default: screenshot to reassess
        return Action(action_type=ActionType.SCREENSHOT)

    def _parse_tool_action(self, block) -> Action:
        """Parse action from tool_use block."""
        input_data = block.input if hasattr(block, "input") else {}
        action_str = input_data.get("action", "screenshot")

        if action_str == "mouse_move":
            coords = input_data.get("coordinate", [0, 0])
            return Action(action_type=ActionType.CLICK, x=coords[0], y=coords[1])
        elif action_str == "type":
            return Action(action_type=ActionType.TYPE, text=input_data.get("text", ""))
        elif action_str == "key":
            return Action(action_type=ActionType.KEY, text=input_data.get("text", ""))
        elif action_str == "screenshot":
            return Action(action_type=ActionType.SCREENSHOT)
        else:
            return Action(action_type=ActionType.SCREENSHOT)
