"""FastAPI router for Computer Use automation endpoints."""

from fastapi import APIRouter, HTTPException

from computer_use.models.schemas import AutomationSession, AutomationTask
from computer_use.pipeline.orchestrator import AutomationPipeline
from computer_use.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/computer-use", tags=["computer-use"])

_pipeline = AutomationPipeline()


@router.post("/execute", response_model=AutomationSession)
async def execute_task(task: AutomationTask) -> AutomationSession:
    """Execute an automation task."""
    try:
        return await _pipeline.execute_task(task)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/health")
async def health() -> dict:
    """Health check."""
    return {"status": "healthy", "service": "computer-use"}
