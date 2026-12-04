from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.services.storage import ConfigStorage
from tests.api.conftest import FakeFactory


def test_serves_frontend_build(tmp_path: Path, factory: FakeFactory) -> None:
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text("<html>controle</html>", encoding="utf-8")
    (static_dir / "manifest.webmanifest").write_text("{}", encoding="utf-8")

    with TestClient(create_app(ConfigStorage(tmp_path / "config.json"), factory, static_dir)) as client:
        assert client.get("/").text == "<html>controle</html>"
        assert client.get("/manifest.webmanifest").headers["content-type"] == "application/manifest+json"
        assert client.get("/api/health").json() == {"status": "ok"}


def test_runs_without_frontend_build(tmp_path: Path, factory: FakeFactory) -> None:
    with TestClient(create_app(ConfigStorage(tmp_path / "config.json"), factory, tmp_path / "static")) as client:
        assert client.get("/").status_code == 404
        assert client.get("/api/health").status_code == 200
