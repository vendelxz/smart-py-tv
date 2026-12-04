from unittest.mock import AsyncMock, MagicMock

import pytest
from aiowebostv import WebOsClient, WebOsTvCommandError, WebOsTvConnectionError, WebOsTvPairError, WebOsTvState

from app.adapters import lg_webos
from app.adapters.lg_webos import LGWebOSAdapter
from app.domain.errors import TVCommandError, TVOfflineError, TVPairingRequiredError
from app.domain.models import ConnectionStatus, MediaAction, NavKey, PowerStatus, TVApp, TVInput, TVState

MACS = {"wifi": "aa:bb:cc:dd:ee:ff"}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    client = MagicMock(spec=WebOsClient)
    client.tv_state = WebOsTvState()
    client.client_key = "key"
    client.mac_addresses = {}
    client.client_session = None
    client.is_connected.return_value = True
    monkeypatch.setattr(lg_webos, "WebOsClient", MagicMock(return_value=client))
    return client


@pytest.fixture
def adapter(client: MagicMock) -> LGWebOSAdapter:
    return LGWebOSAdapter("192.168.0.110", "key", MACS)


async def test_connect_registers_callback_once(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    await adapter.connect()
    await adapter.connect()

    client.register_state_update_callback.assert_awaited_once()
    assert client.connect.await_count == 2


@pytest.mark.parametrize(
    ("lib_error", "domain_error"),
    [(WebOsTvPairError("x"), TVPairingRequiredError), (WebOsTvConnectionError("x"), TVOfflineError)],
)
async def test_connect_translates_errors(
    adapter: LGWebOSAdapter, client: MagicMock, lib_error: Exception, domain_error: type[Exception]
) -> None:
    client.connect.side_effect = lib_error

    with pytest.raises(domain_error):
        await adapter.connect()


async def test_command_requires_connection(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    client.is_connected.return_value = False

    with pytest.raises(TVOfflineError):
        await adapter.send_navigation(NavKey.UP)
    client.button.assert_not_awaited()


async def test_command_error_is_translated(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    client.set_input.side_effect = WebOsTvCommandError("x")

    with pytest.raises(TVCommandError):
        await adapter.set_input("HDMI_1")


async def test_commands_call_library(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    await adapter.send_navigation(NavKey.HOME)
    await adapter.set_volume(15)
    await adapter.set_mute(True)
    await adapter.media(MediaAction.FAST_FORWARD)
    await adapter.launch_app("netflix")

    client.button.assert_awaited_once_with("HOME")
    client.set_volume.assert_awaited_once_with(15)
    client.set_mute.assert_awaited_once_with(True)
    client.fast_forward.assert_awaited_once()
    client.launch_app.assert_awaited_once_with("netflix")


async def test_power_on_connected_uses_power_on(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    await adapter.power_on()

    client.power_on.assert_awaited_once()
    client.turn_on.assert_not_awaited()


async def test_power_on_disconnected_sends_wake_on_lan(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    client.is_connected.return_value = False

    await adapter.power_on()

    client.turn_on.assert_awaited_once_with(list(MACS.values()))


def test_state_conversion(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    client.tv_state.is_on = True
    client.tv_state.volume = 12
    client.tv_state.muted = False
    client.tv_state.current_app_id = "com.webos.app.hdmi1"
    client.tv_state.apps = {"netflix": {"id": "netflix", "title": "Netflix", "icon": "http://tv/netflix.png"}}
    client.tv_state.inputs = {
        "com.webos.app.hdmi1": {"id": "HDMI_1", "label": "HDMI 1", "appId": "com.webos.app.hdmi1"},
    }

    assert adapter.get_state() == TVState(
        connection=ConnectionStatus.CONNECTED,
        power=PowerStatus.ON,
        volume=12,
        muted=False,
        current_app="com.webos.app.hdmi1",
        input="HDMI_1",
        apps=(TVApp(id="netflix", title="Netflix", icon="http://tv/netflix.png"),),
        inputs=(TVInput(id="HDMI_1", label="HDMI 1"),),
    )


async def test_lib_state_reaches_subscribers(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    received: list[TVState] = []

    async def on_state(state: TVState) -> None:
        received.append(state)

    adapter.subscribe(on_state)
    await adapter.connect()
    lib_callback = client.register_state_update_callback.await_args.args[0]
    client.tv_state.volume = 20

    await lib_callback(client.tv_state)

    assert received[-1].volume == 20


def test_credentials_fall_back_to_stored_macs(adapter: LGWebOSAdapter) -> None:
    assert adapter.get_credentials().macs == MACS


async def test_disconnect_closes_session(adapter: LGWebOSAdapter, client: MagicMock) -> None:
    client.client_session = object()
    client.disconnect = AsyncMock(side_effect=WebOsTvConnectionError("x"))

    await adapter.disconnect()

    client.close_client_session.assert_awaited_once()
