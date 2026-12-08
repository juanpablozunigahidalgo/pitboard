"""Fleet list for the radio desk."""

from app.db.repository import TaskRepository
from app.domain.assets import Asset, AssetIn, AssetPatch, AssetSpecs


class AssetNotFound(Exception):
    pass


class AssetExists(Exception):
    pass


class AssetService:
    def __init__(self, repo: TaskRepository) -> None:
        self.repo = repo

    def list_assets(self) -> list[Asset]:
        return self.repo.list_assets()

    def create(self, incoming: AssetIn) -> Asset:
        asset = Asset(
            id=incoming.id.upper(),
            model_name=incoming.model_name,
            kind=incoming.kind,
            manufacturer=incoming.manufacturer,
            description=incoming.description,
            specs=incoming.specs,
        )
        if self.repo.get_asset(asset.id) is not None:
            raise AssetExists()
        self.repo.insert_asset(asset)
        return asset

    def update(self, asset_id: str, patch: AssetPatch) -> Asset:
        current = self.repo.get_asset(asset_id)
        if current is None:
            raise AssetNotFound()
        data = current.model_dump()
        updates = patch.model_dump(exclude_unset=True)
        if "specs" in updates and updates["specs"] is not None:
            merged = {**data["specs"], **updates["specs"]}
            updates["specs"] = AssetSpecs.model_validate(merged).model_dump()
        data.update(updates)
        asset = Asset.model_validate(data)
        self.repo.update_asset(asset)
        return asset

    def delete(self, asset_id: str) -> None:
        if not self.repo.delete_asset(asset_id):
            raise AssetNotFound()
