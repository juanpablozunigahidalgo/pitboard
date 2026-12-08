from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()


class LlmView(BaseModel):
    provider: str
    model: str | None
    base_url: str
    local_model: str
    local_base_url: str
    external_model: str
    external_base_url: str
    key_set: bool
    capture: str


class LlmUpdate(BaseModel):
    provider: str = Field(max_length=40)
    local_model: str = Field(default="", max_length=120)
    local_base_url: str = Field(default="", max_length=300)
    external_model: str = Field(default="", max_length=120)
    external_base_url: str = Field(default="", max_length=300)
    # Empty or omitted keeps the key already in memory. The key is never returned.
    api_key: str | None = Field(default=None, max_length=400)


class LocalModels(BaseModel):
    models: list[str]


@router.get("/llm", response_model=LlmView)
def read_llm(request: Request) -> LlmView:
    return LlmView.model_validate(request.app.state.llm.view())


@router.put("/llm", response_model=LlmView)
def update_llm(body: LlmUpdate, request: Request) -> LlmView:
    try:
        request.app.state.llm.configure(
            provider=body.provider,
            local_model=body.local_model,
            local_base_url=body.local_base_url,
            external_model=body.external_model,
            external_base_url=body.external_base_url,
            api_key=body.api_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return LlmView.model_validate(request.app.state.llm.view())


@router.get("/llm/models", response_model=LocalModels)
async def local_models(request: Request) -> LocalModels:
    names = await request.app.state.llm.local_models()
    return LocalModels(models=names)
