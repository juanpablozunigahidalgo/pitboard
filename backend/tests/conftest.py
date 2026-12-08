import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app


@pytest.fixture
def client(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "pitboard.sqlite3"),
        seed_on_empty=False,
        _env_file=None,
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
