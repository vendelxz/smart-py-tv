from pathlib import Path

from fastapi.testclient import TestClient

from app.domain.models import DiscoveredTV
from app.main import create_app
from app.services.storage import ConfigStorage
from tests.api.conftest import FakeFactory, connection_of, wait_until


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_list_tvs(client: TestClient) -> None:
    wait_until(lambda: connection_of(client, "sala") == "connected")

    assert client.get("/api/tvs").json() == [
        {"id": "sala", "name": "TV da sala", "host": "192.168.0.110", "connection": "connected"}
    ]


def test_add_tv_waits_for_pairing(client: TestClient, storage: ConfigStorage) -> None:
    response = client.post("/api/tvs", json={"name": "Quarto", "host": "192.168.0.111"})

    assert response.status_code == 201
    tv_id = response.json()["id"]
    wait_until(lambda: connection_of(client, tv_id) == "pairing_required")
    assert [tv.host for tv in storage.load()] == ["192.168.0.110", "192.168.0.111"]


def test_add_tv_rejects_same_host(client: TestClient) -> None:
    response = client.post("/api/tvs", json={"name": "Outra", "host": "192.168.0.110"})

    assert response.status_code == 409
    assert response.json()["code"] == "tv_already_registered"


def test_add_tv_validates_body(client: TestClient) -> None:
    assert client.post("/api/tvs", json={"name": "", "host": "192.168.0.111"}).status_code == 422


def test_pair_saves_new_key(client: TestClient, storage: ConfigStorage) -> None:
    tv_id = client.post("/api/tvs", json={"name": "Quarto", "host": "192.168.0.111"}).json()["id"]
    wait_until(lambda: connection_of(client, tv_id) == "pairing_required")

    response = client.post(f"/api/tvs/{tv_id}/pair")

    assert response.status_code == 200
    assert next(tv for tv in storage.load() if tv.id == tv_id).client_key == "fake-key"
    wait_until(lambda: connection_of(client, tv_id) == "connected")


def test_pair_rejected_keeps_old_key(client: TestClient, storage: ConfigStorage, factory: FakeFactory) -> None:
    wait_until(lambda: connection_of(client, "sala") == "connected")
    key_before = storage.load()[0].client_key
    factory.paired = False

    response = client.post("/api/tvs/sala/pair")

    assert response.status_code == 409
    assert response.json() == {"code": "pairing_required", "message": "A TV precisa ser pareada de novo"}
    assert storage.load()[0].client_key == key_before


def test_remove_tv(client: TestClient, storage: ConfigStorage) -> None:
    assert client.delete("/api/tvs/sala").status_code == 204

    assert client.get("/api/tvs").json() == []
    assert storage.load() == []
    assert client.delete("/api/tvs/sala").json()["code"] == "tv_not_found"


def test_discover_lists_found_tvs(tmp_path: Path, factory: FakeFactory) -> None:
    async def discoverer() -> list[DiscoveredTV]:
        return [DiscoveredTV(host="192.168.0.110", name="[LG] webOS TV", model="28MT49S-PSS")]

    app = create_app(ConfigStorage(tmp_path / "config.json"), factory, discoverer=discoverer)
    with TestClient(app) as client:
        response = client.get("/api/tvs/discover")

    assert response.json() == [{"host": "192.168.0.110", "name": "[LG] webOS TV", "model": "28MT49S-PSS"}]
