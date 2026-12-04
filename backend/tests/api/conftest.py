import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.fake import FakeTVController
from app.domain.models import TVApp, TVInput
from app.main import create_app
from app.services import tv_manager
from app.services.storage import ConfigStorage, StoredTV


class FakeFactory:
    def __init__(self) -> None:
        self.created: list[FakeTVController] = []
        self.paired = True

    def __call__(self, tv: StoredTV) -> FakeTVController:
        fake = FakeTVController(
            apps=(TVApp(id="netflix", title="Netflix"),), inputs=(TVInput(id="HDMI_1", label="HDMI 1"),)
        )
        fake.paired = self.paired
        self.created.append(fake)
        return fake

    @property
    def last(self) -> FakeTVController:
        return self.created[-1]


@pytest.fixture(autouse=True)
def fast_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tv_manager, "BACKOFF_DELAYS", (0.01,))


@pytest.fixture
def storage(tmp_path: Path) -> ConfigStorage:
    storage = ConfigStorage(tmp_path / "config.json")
    storage.save([StoredTV(id="sala", name="TV da sala", host="192.168.0.110", client_key="old-key")])
    return storage


@pytest.fixture
def factory() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def client(storage: ConfigStorage, factory: FakeFactory) -> Iterator[TestClient]:
    with TestClient(create_app(storage, factory)) as client:
        yield client


def wait_until(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 2
    while not condition():
        assert time.monotonic() < deadline, "condição não atingida"
        time.sleep(0.01)


def connection_of(client: TestClient, tv_id: str) -> str:
    return next(str(tv["connection"]) for tv in client.get("/api/tvs").json() if tv["id"] == tv_id)
