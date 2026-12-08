from fastapi import APIRouter, Request

from app.services.capture import CaptureDraft, CaptureText

router = APIRouter()


@router.post("/capture", response_model=CaptureDraft)
async def capture(body: CaptureText, request: Request) -> CaptureDraft:
    return await request.app.state.capture.draft(body.text, body.excerpt)
