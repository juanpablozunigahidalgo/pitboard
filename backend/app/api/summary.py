from typing import Literal

from fastapi import APIRouter, Request

from app.domain.models import Status
from app.services.summary import ShiftSummary

router = APIRouter()


@router.post("/summary", response_model=ShiftSummary)
async def summarise(
    request: Request,
    scope: Literal["open", "done", "all"] = "open",
) -> ShiftSummary:
    status = None if scope == "all" else Status(scope)
    return await request.app.state.summary.summarise(status)
