import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from typing import Any

from aiowebostv import (
    WebOsClient,
    WebOsTvCommandError,
    WebOsTvConnectionError,
    WebOsTvError,
    WebOsTvPairError,
    WebOsTvState,
    WebOsTvWakeError,
)

from app.domain.controller import StateCallback
from app.domain.errors import TVCommandError, TVOfflineError, TVPairingRequiredError
from app.domain.models import (
    ConnectionStatus,
    MediaAction,
    NavKey,
    PowerStatus,
    TVApp,
    TVCredentials,
    TVInput,
    TVState,
)

COMMAND_TIMEOUT = 10
VOLUME_STEP_DELAY_MS = 100


class LGWebOSAdapter:
    def __init__(self, host: str, client_key: str | None, macs: dict[str, str]) -> None:
        self._client = WebOsClient(host, client_key=client_key)
        self._client.set_volume_step_delay(VOLUME_STEP_DELAY_MS)
        self._macs = macs
        self._callbacks: list[StateCallback] = []
        self._registered = False

    async def connect(self) -> None:
        if not self._registered:
            await self._client.register_state_update_callback(self._on_lib_state)
            self._registered = True
        try:
            await self._client.connect()
        except WebOsTvPairError as err:
            raise TVPairingRequiredError() from err
        except WebOsTvConnectionError as err:
            raise TVOfflineError() from err

    async def disconnect(self) -> None:
        # No encerramento um erro da conexão que já caiu não interessa
        with contextlib.suppress(WebOsTvError):
            await self._client.disconnect()
        if self._client.client_session is not None:
            await self._client.close_client_session()

    async def wait_closed(self) -> None:
        # A tarefa de conexão da lib só termina quando a conexão cai
        task = self._client.connect_task
        if task is not None:
            await asyncio.wait({task})

    async def power_on(self) -> None:
        if self._client.is_connected():
            await self._run(self._client.power_on)
            return
        try:
            await self._client.turn_on(list(self._macs.values()) or None)
        except WebOsTvWakeError as err:
            raise TVCommandError("Não foi possível enviar o Wake-on-LAN") from err

    async def power_off(self) -> None:
        await self._run(self._client.power_off)

    async def set_volume(self, level: int) -> None:
        await self._run(lambda: self._client.set_volume(level))

    async def volume_up(self) -> None:
        await self._run(self._client.volume_up)

    async def volume_down(self) -> None:
        await self._run(self._client.volume_down)

    async def set_mute(self, muted: bool) -> None:
        await self._run(lambda: self._client.set_mute(muted))

    async def send_navigation(self, key: NavKey) -> None:
        await self._run(lambda: self._client.button(key.value))

    async def media(self, action: MediaAction) -> None:
        calls: dict[MediaAction, Callable[[], Awaitable[object]]] = {
            MediaAction.PLAY: self._client.play,
            MediaAction.PAUSE: self._client.pause,
            MediaAction.STOP: self._client.stop,
            MediaAction.REWIND: self._client.rewind,
            MediaAction.FAST_FORWARD: self._client.fast_forward,
        }
        await self._run(calls[action])

    async def launch_app(self, app_id: str) -> None:
        await self._run(lambda: self._client.launch_app(app_id))

    async def set_input(self, input_id: str) -> None:
        await self._run(lambda: self._client.set_input(input_id))

    def get_state(self) -> TVState:
        return self._to_domain(self._client.tv_state)

    def get_credentials(self) -> TVCredentials:
        return TVCredentials(client_key=self._client.client_key, macs=self._client.mac_addresses or self._macs)

    def subscribe(self, callback: StateCallback) -> Callable[[], None]:
        self._callbacks.append(callback)
        return lambda: self._callbacks.remove(callback)

    async def _run(self, call: Callable[[], Awaitable[object]]) -> None:
        if not self._client.is_connected():
            raise TVOfflineError()
        try:
            async with asyncio.timeout(COMMAND_TIMEOUT):
                await call()
        except WebOsTvCommandError as err:
            raise TVCommandError() from err
        except WebOsTvConnectionError as err:
            raise TVOfflineError() from err
        except TimeoutError as err:
            raise TVCommandError() from err

    async def _on_lib_state(self, lib_state: WebOsTvState) -> None:
        state = self._to_domain(lib_state)
        for callback in list(self._callbacks):
            await callback(state)

    def _to_domain(self, lib_state: WebOsTvState) -> TVState:
        inputs: list[dict[str, Any]] = list(lib_state.inputs.values())
        # A entrada ativa aparece como o app atual (ex.: com.webos.app.hdmi1)
        current_input = next((i["id"] for i in inputs if i.get("appId") == lib_state.current_app_id), None)
        return TVState(
            connection=ConnectionStatus.CONNECTED if self._client.is_connected() else ConnectionStatus.OFFLINE,
            power=PowerStatus.ON if lib_state.is_on else PowerStatus.OFF,
            volume=lib_state.volume,
            muted=lib_state.muted,
            current_app=lib_state.current_app_id or None,
            input=current_input,
            apps=tuple(
                TVApp(id=app["id"], title=app.get("title", app["id"]), icon=app.get("icon"))
                for app in lib_state.apps.values()
            ),
            inputs=tuple(TVInput(id=i["id"], label=i.get("label", i["id"])) for i in inputs),
        )
