"""
Pre-built automation task templates.

Provides reusable task definitions for common automation scenarios
like form filling, navigation, and data extraction.
"""

from computer_use.models.schemas import AutomationTask


def web_login(url: str, max_steps: int = 15, timeout: int = 60) -> AutomationTask:
    """
    Create a task to log into a web application.

    Args:
        url: Login page URL.
        max_steps: Maximum automation steps.
        timeout: Timeout in seconds.

    Returns:
        Configured AutomationTask.
    """
    return AutomationTask(
        task_id="web-login",
        description=(
            "Navigate to the login page, locate the username and password fields, "
            "enter the provided credentials, and submit the form. "
            "Confirm successful login by checking for a dashboard or welcome element."
        ),
        url=url,
        max_steps=max_steps,
        timeout_seconds=timeout,
    )


def form_fill(url: str, fields: dict[str, str], max_steps: int = 30, timeout: int = 120) -> AutomationTask:
    """
    Create a task to fill out a web form.

    Args:
        url: Form page URL.
        fields: Mapping of field labels/names to values.
        max_steps: Maximum automation steps.
        timeout: Timeout in seconds.

    Returns:
        Configured AutomationTask.
    """
    field_instructions = "; ".join(f"{k}: {v}" for k, v in fields.items())
    return AutomationTask(
        task_id="form-fill",
        description=(
            f"Fill out the form at the given URL with these values: {field_instructions}. "
            "Tab between fields or click each field before typing. Submit when complete."
        ),
        url=url,
        max_steps=max_steps,
        timeout_seconds=timeout,
    )


def navigate_and_extract(url: str, target: str, max_steps: int = 20, timeout: int = 90) -> AutomationTask:
    """
    Create a task to navigate a site and extract information.

    Args:
        url: Starting URL.
        target: Description of the information to extract.
        max_steps: Maximum automation steps.
        timeout: Timeout in seconds.

    Returns:
        Configured AutomationTask.
    """
    return AutomationTask(
        task_id="navigate-extract",
        description=(
            f"Starting at {url}, navigate the interface to locate and extract: {target}. "
            "Report the extracted information in the final result."
        ),
        url=url,
        max_steps=max_steps,
        timeout_seconds=timeout,
    )


def click_sequence(description: str, max_steps: int = 10, timeout: int = 60) -> AutomationTask:
    """
    Create a task for a multi-click workflow.

    Args:
        description: Human description of what to click and in what order.
        max_steps: Maximum automation steps.
        timeout: Timeout in seconds.

    Returns:
        Configured AutomationTask.
    """
    return AutomationTask(
        task_id="click-sequence",
        description=description,
        max_steps=max_steps,
        timeout_seconds=timeout,
    )


# Registry of built-in task templates for programmatic access
TASK_TEMPLATES = {
    "web-login": web_login,
    "form-fill": form_fill,
    "navigate-extract": navigate_and_extract,
    "click-sequence": click_sequence,
}
