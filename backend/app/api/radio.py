from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.services.radio import RadioNotFound, RadioReply, RadioResult, RadioStart

router = APIRouter()


@router.post("/radio/start", response_model=RadioResult)
async def start_radio(body: RadioStart, request: Request) -> RadioResult:
    return await request.app.state.radio.start(body)


@router.post("/radio/{session_id}/reply", response_model=RadioResult)
async def reply_radio(
    session_id: str, body: RadioReply, request: Request
) -> RadioResult:
    try:
        return await request.app.state.radio.reply(session_id, body)
    except KeyError as exc:
        raise RadioNotFound() from exc


def register_radio_errors(app) -> None:
    @app.exception_handler(RadioNotFound)
    async def _missing(_request: Request, _exc: RadioNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "Radio session not found"})
