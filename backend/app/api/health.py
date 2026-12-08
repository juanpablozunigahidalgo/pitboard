from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()


class Health(BaseModel):
    status: str
    site_name: str
    site_timezone: str


@router.get("/health", response_model=Health)
def health(request: Request) -> Health:
    settings = request.app.state.settings
    return Health(
        status="ok",
        site_name=settings.site_name,
        site_timezone=settings.site_timezone,
    )
