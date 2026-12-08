from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.llm.instruction import DEFAULT_INSTRUCTION

router = APIRouter()


class SiteInstruction(BaseModel):
    body: str
    is_default: bool


class InstructionUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=8000)


@router.get("/instruction", response_model=SiteInstruction)
def read_instruction(request: Request) -> SiteInstruction:
    body = request.app.state.repo.get_instruction()
    return SiteInstruction(body=body, is_default=body.strip() == DEFAULT_INSTRUCTION.strip())


@router.put("/instruction", response_model=SiteInstruction)
def update_instruction(body: InstructionUpdate, request: Request) -> SiteInstruction:
    try:
        saved = request.app.state.repo.save_instruction(body.body)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return SiteInstruction(body=saved, is_default=saved.strip() == DEFAULT_INSTRUCTION.strip())


@router.post("/instruction/reset", response_model=SiteInstruction)
def reset_instruction(request: Request) -> SiteInstruction:
    saved = request.app.state.repo.reset_instruction()
    return SiteInstruction(body=saved, is_default=True)
