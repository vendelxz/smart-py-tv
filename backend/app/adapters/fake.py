import asyncio
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from app.domain.controller import StateCallback
from app.domain.errors import TVOfflineError, TVPairingRequiredError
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


class FakeTVController:
    def __init__(self, apps: tuple[TVApp, ...] = (), inputs: tuple[TVInput, ...] = ()) -> None:
        self.online = True
        self.paired = True
        self.credentials = TVCredentials(client_key="fake-key", macs={"wifi": "aa:bb:cc:dd:ee:ff"})
        self.sent: list[NavKey | MediaAction] = []
        self._state = TVState(volume=10, muted=False, apps=apps, inputs=inputs)
        self._callbacks: list[StateCallback] = []
        self._closed = asyncio.Event()

    async def connect(self) -> None:
        if not self.online:
            raise TVOfflineError()
        if not self.paired:
            raise TVPairingRequiredError()
        self._closed.clear()
        await self._update(connection=ConnectionStatus.CONNECTED, power=PowerStatus.ON)

    async def disconnect(self) -> None:
        self._closed.set()
        await self._update(connection=ConnectionStatus.OFFLINE)

    async def wait_closed(self) -> None:
        await self._closed.wait()

    async def simulate_drop(self) -> None:
        self.online = False
        self._closed.set()
        await self._update(connection=ConnectionStatus.OFFLINE, power=PowerStatus.OFF)

    async def power_on(self) -> None:
        # Igual a TV real: Wake-on-LAN não liga a TV, só sai do standby conectada
        self._ensure_connected()
        await self._update(power=PowerStatus.ON)

    async def power_off(self) -> None:
        self._ensure_connected()
        await self._update(power=PowerStatus.OFF)

    async def set_volume(self, level: int) -> None:
        self._ensure_connected()
        await self._update(volume=level)

    async def volume_up(self) -> None:
        self._ensure_connected()
        await self._update(volume=min(100, (self._state.volume or 0) + 1))

    async def volume_down(self) -> None:
        self._ensure_connected()
        await self._update(volume=max(0, (self._state.volume or 0) - 1))

    async def set_mute(self, muted: bool) -> None:
        self._ensure_connected()
        await self._update(muted=muted)

    async def send_navigation(self, key: NavKey) -> None:
        self._ensure_connected()
        self.sent.append(key)

    async def media(self, action: MediaAction) -> None:
        self._ensure_connected()
        self.sent.append(action)

    async def launch_app(self, app_id: str) -> None:
        self._ensure_connected()
        await self._update(current_app=app_id)

    async def set_input(self, input_id: str) -> None:
        self._ensure_connected()
        await self._update(input=input_id)

    def get_state(self) -> TVState:
        return self._state

    def get_credentials(self) -> TVCredentials:
        return self.credentials

    def subscribe(self, callback: StateCallback) -> Callable[[], None]:
        self._callbacks.append(callback)
        return lambda: self._callbacks.remove(callback)

    def _ensure_connected(self) -> None:
        if self._state.connection != ConnectionStatus.CONNECTED:
            raise TVOfflineError()

    async def _update(self, **changes: Any) -> None:
        self._state = replace(self._state, **changes)
        for callback in list(self._callbacks):
            await callback(self._state)
