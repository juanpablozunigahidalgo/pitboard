from fastapi import APIRouter, Request, Response

from app.domain.assets import Asset, AssetIn, AssetPatch
from app.services.assets import AssetExists, AssetNotFound

router = APIRouter()


@router.get("/assets", response_model=list[Asset])
def list_assets(request: Request) -> list[Asset]:
    return request.app.state.assets.list_assets()


@router.post("/assets", response_model=Asset, status_code=201)
def create_asset(body: AssetIn, request: Request) -> Asset:
    return request.app.state.assets.create(body)


@router.patch("/assets/{asset_id}", response_model=Asset)
def update_asset(asset_id: str, body: AssetPatch, request: Request) -> Asset:
    return request.app.state.assets.update(asset_id, body)


@router.delete("/assets/{asset_id}", status_code=204)
def delete_asset(asset_id: str, request: Request) -> Response:
    request.app.state.assets.delete(asset_id)
    return Response(status_code=204)


def register_asset_errors(app) -> None:
    from fastapi.responses import JSONResponse

    @app.exception_handler(AssetNotFound)
    async def _missing(_request: Request, _exc: AssetNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "Asset not found"})

    @app.exception_handler(AssetExists)
    async def _exists(_request: Request, _exc: AssetExists) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": "Asset already exists"})
