import asyncio
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest

from app.adapters.fake import FakeTVController
from app.domain.models import ConnectionStatus, TVCredentials, TVState
from app.services import tv_manager
from app.services.storage import ConfigStorage, StoredTV
from app.services.tv_manager import TVManager


@pytest.fixture(autouse=True)
def fast_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tv_manager, "BACKOFF_DELAYS", (0.01,))


@pytest.fixture
def storage(tmp_path: Path) -> ConfigStorage:
    storage = ConfigStorage(tmp_path / "config.json")
    storage.save([StoredTV(id="sala", name="TV da sala", host="192.168.0.110", client_key="old-key")])
    return storage


@pytest.fixture
def fake() -> FakeTVController:
    return FakeTVController()


@pytest.fixture
async def manager(storage: ConfigStorage, fake: FakeTVController) -> AsyncIterator[TVManager]:
    manager = TVManager(storage, lambda tv: fake)
    yield manager
    await manager.stop()


async def wait_for(condition: Callable[[], bool]) -> None:
    async with asyncio.timeout(2):
        while not condition():  # noqa: ASYNC110
            await asyncio.sleep(0.005)


def connection(manager: TVManager) -> ConnectionStatus:
    return manager.get_state("sala").connection


async def test_connects_and_saves_new_credentials(
    manager: TVManager, storage: ConfigStorage, fake: FakeTVController
) -> None:
    await manager.start()

    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)
    await wait_for(lambda: storage.load()[0].client_key == "fake-key")
    assert storage.load()[0].macs == fake.credentials.macs


async def test_keeps_file_when_credentials_did_not_change(
    manager: TVManager, storage: ConfigStorage, fake: FakeTVController, tmp_path: Path
) -> None:
    fake.credentials = TVCredentials(client_key="old-key", macs={})
    before = (tmp_path / "config.json").stat().st_mtime_ns

    await manager.start()
    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)

    assert (tmp_path / "config.json").stat().st_mtime_ns == before


async def test_tv_without_key_requires_pairing(tmp_path: Path, fake: FakeTVController) -> None:
    storage = ConfigStorage(tmp_path / "config.json")
    storage.save([StoredTV(id="sala", name="TV da sala", host="192.168.0.110")])
    manager = TVManager(storage, lambda tv: fake)

    await manager.start()
    await wait_for(lambda: connection(manager) == ConnectionStatus.PAIRING_REQUIRED)
    await manager.stop()

    assert fake.get_state().connection == ConnectionStatus.OFFLINE


async def test_pair_error_stops_supervisor(manager: TVManager, fake: FakeTVController) -> None:
    fake.paired = False

    await manager.start()
    await wait_for(lambda: connection(manager) == ConnectionStatus.PAIRING_REQUIRED)

    fake.paired = True
    await asyncio.sleep(0.05)
    assert connection(manager) == ConnectionStatus.PAIRING_REQUIRED


async def test_retries_until_tv_is_online(manager: TVManager, fake: FakeTVController) -> None:
    fake.online = False

    await manager.start()
    await wait_for(lambda: connection(manager) == ConnectionStatus.OFFLINE)

    fake.online = True
    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)


async def test_reconnects_after_drop(manager: TVManager, fake: FakeTVController) -> None:
    await manager.start()
    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)

    await fake.simulate_drop()
    await wait_for(lambda: connection(manager) != ConnectionStatus.CONNECTED)

    fake.online = True
    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)


async def test_subscribers_receive_merged_state(manager: TVManager, fake: FakeTVController) -> None:
    received: list[TVState] = []

    async def on_state(state: TVState) -> None:
        received.append(state)

    await manager.start()
    manager.subscribe("sala", on_state)
    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)

    await fake.set_volume(30)

    assert received[-1].volume == 30
    assert received[-1].connection == ConnectionStatus.CONNECTED


async def test_failing_subscriber_does_not_break_others(manager: TVManager, fake: FakeTVController) -> None:
    received: list[TVState] = []

    async def broken(state: TVState) -> None:
        raise RuntimeError("falhou")

    async def on_state(state: TVState) -> None:
        received.append(state)

    await manager.start()
    manager.subscribe("sala", broken)
    manager.subscribe("sala", on_state)
    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)

    await fake.set_volume(30)

    assert received[-1].volume == 30


async def test_stop_disconnects(storage: ConfigStorage, fake: FakeTVController) -> None:
    manager = TVManager(storage, lambda tv: fake)
    await manager.start()
    await wait_for(lambda: connection(manager) == ConnectionStatus.CONNECTED)

    await manager.stop()

    assert fake.get_state().connection == ConnectionStatus.OFFLINE
