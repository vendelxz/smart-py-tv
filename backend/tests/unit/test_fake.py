import pytest

from app.adapters.fake import FakeTVController
from app.domain.controller import TVControllerInterface
from app.domain.errors import TVOfflineError, TVPairingRequiredError
from app.domain.models import ConnectionStatus, MediaAction, NavKey, PowerStatus, TVState


async def connected_tv() -> FakeTVController:
    tv = FakeTVController()
    await tv.connect()
    return tv


def test_fake_implements_contract() -> None:
    tv: TVControllerInterface = FakeTVController()
    assert tv.get_state().connection == ConnectionStatus.OFFLINE


async def test_connect_notifies_subscribers() -> None:
    tv = FakeTVController()
    received: list[TVState] = []

    async def on_state(state: TVState) -> None:
        received.append(state)

    tv.subscribe(on_state)
    await tv.connect()

    assert received[-1].connection == ConnectionStatus.CONNECTED
    assert received[-1].power == PowerStatus.ON


async def test_unsubscribe_stops_notifications() -> None:
    tv = FakeTVController()
    received: list[TVState] = []

    async def on_state(state: TVState) -> None:
        received.append(state)

    unsubscribe = tv.subscribe(on_state)
    unsubscribe()
    await tv.connect()

    assert received == []


async def test_connect_offline_raises() -> None:
    tv = FakeTVController()
    tv.online = False

    with pytest.raises(TVOfflineError):
        await tv.connect()


async def test_connect_unpaired_raises() -> None:
    tv = FakeTVController()
    tv.paired = False

    with pytest.raises(TVPairingRequiredError):
        await tv.connect()


async def test_commands_require_connection() -> None:
    tv = FakeTVController()

    with pytest.raises(TVOfflineError):
        await tv.send_navigation(NavKey.UP)
    with pytest.raises(TVOfflineError):
        await tv.power_on()


async def test_volume_stays_between_0_and_100() -> None:
    tv = await connected_tv()

    await tv.set_volume(100)
    await tv.volume_up()
    assert tv.get_state().volume == 100

    await tv.set_volume(0)
    await tv.volume_down()
    assert tv.get_state().volume == 0


async def test_commands_update_state() -> None:
    tv = await connected_tv()

    await tv.set_mute(True)
    await tv.launch_app("netflix")
    await tv.set_input("HDMI_1")
    await tv.send_navigation(NavKey.HOME)
    await tv.media(MediaAction.PAUSE)

    state = tv.get_state()
    assert state.muted is True
    assert state.current_app == "netflix"
    assert state.input == "HDMI_1"
    assert tv.sent == [NavKey.HOME, MediaAction.PAUSE]


async def test_power_off_keeps_standby_connection() -> None:
    tv = await connected_tv()

    await tv.power_off()
    assert tv.get_state().power == PowerStatus.OFF
    assert tv.get_state().connection == ConnectionStatus.CONNECTED

    await tv.power_on()
    assert tv.get_state().power == PowerStatus.ON


async def test_simulate_drop_goes_offline() -> None:
    tv = await connected_tv()

    await tv.simulate_drop()

    assert tv.get_state().connection == ConnectionStatus.OFFLINE
    with pytest.raises(TVOfflineError):
        await tv.connect()
