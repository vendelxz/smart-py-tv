import asyncio
import functools
import logging
from collections.abc import Callable
from dataclasses import replace

from app.domain.controller import StateCallback, TVControllerInterface
from app.domain.errors import TVError, TVPairingRequiredError
from app.domain.models import ConnectionStatus, TVState
from app.services.storage import ConfigStorage, StoredTV

logger = logging.getLogger(__name__)

BACKOFF_DELAYS: tuple[float, ...] = (1, 2, 5, 10, 30)

ControllerFactory = Callable[[StoredTV], TVControllerInterface]


class TVManager:
    def __init__(self, storage: ConfigStorage, controller_factory: ControllerFactory) -> None:
        self._storage = storage
        self._factory = controller_factory
        self._tvs: dict[str, StoredTV] = {}
        self._controllers: dict[str, TVControllerInterface] = {}
        self._connection: dict[str, ConnectionStatus] = {}
        self._subscribers: dict[str, list[StateCallback]] = {}
        self._supervisors: dict[str, asyncio.Task[None]] = {}
        self._save_lock = asyncio.Lock()

    async def start(self) -> None:
        for tv in await asyncio.to_thread(self._storage.load):
            self._tvs[tv.id] = tv
            self._subscribers[tv.id] = []
            self._connection[tv.id] = ConnectionStatus.OFFLINE
            controller = self._factory(tv)
            self._controllers[tv.id] = controller
            controller.subscribe(functools.partial(self._notify, tv.id))
            self._supervisors[tv.id] = asyncio.create_task(self._supervise(tv.id))

    async def stop(self) -> None:
        for task in self._supervisors.values():
            task.cancel()
        await asyncio.gather(*self._supervisors.values(), return_exceptions=True)
        for controller in self._controllers.values():
            await controller.disconnect()

    def get_controller(self, tv_id: str) -> TVControllerInterface:
        return self._controllers[tv_id]

    def get_state(self, tv_id: str) -> TVState:
        return replace(self._controllers[tv_id].get_state(), connection=self._connection[tv_id])

    def subscribe(self, tv_id: str, callback: StateCallback) -> Callable[[], None]:
        subscribers = self._subscribers[tv_id]
        subscribers.append(callback)
        return lambda: subscribers.remove(callback)

    async def _supervise(self, tv_id: str) -> None:
        controller = self._controllers[tv_id]
        if self._tvs[tv_id].client_key is None:
            # Conectar sem key faria a TV pedir pareamento a cada tentativa
            await self._set_connection(tv_id, ConnectionStatus.PAIRING_REQUIRED)
            return

        attempt = 0
        while True:
            await self._set_connection(tv_id, ConnectionStatus.CONNECTING)
            try:
                await controller.connect()
            except TVPairingRequiredError:
                await self._set_connection(tv_id, ConnectionStatus.PAIRING_REQUIRED)
                return
            except TVError:
                await self._set_connection(tv_id, ConnectionStatus.OFFLINE)
            except Exception:
                # O supervisor não pode morrer: qualquer falha vira nova tentativa
                logger.exception("Falha inesperada ao conectar na TV %s", tv_id)
                await self._set_connection(tv_id, ConnectionStatus.OFFLINE)
            else:
                attempt = 0
                await self._set_connection(tv_id, ConnectionStatus.CONNECTED)
                await self._save_credentials(tv_id)
                await controller.wait_closed()
                await self._set_connection(tv_id, ConnectionStatus.OFFLINE)

            await asyncio.sleep(BACKOFF_DELAYS[min(attempt, len(BACKOFF_DELAYS) - 1)])
            attempt += 1

    async def _set_connection(self, tv_id: str, status: ConnectionStatus) -> None:
        if self._connection[tv_id] == status:
            return
        logger.info("TV %s: %s", tv_id, status.value)
        self._connection[tv_id] = status
        await self._notify(tv_id, self._controllers[tv_id].get_state())

    async def _notify(self, tv_id: str, state: TVState) -> None:
        merged = replace(state, connection=self._connection[tv_id])
        results = await asyncio.gather(*(cb(merged) for cb in list(self._subscribers[tv_id])), return_exceptions=True)
        for result in results:
            if isinstance(result, Exception):
                logger.error("Falha ao repassar estado da TV %s", tv_id, exc_info=result)

    async def _save_credentials(self, tv_id: str) -> None:
        credentials = self._controllers[tv_id].get_credentials()
        tv = self._tvs[tv_id]
        if (credentials.client_key, credentials.macs) == (tv.client_key, tv.macs):
            return
        self._tvs[tv_id] = replace(tv, client_key=credentials.client_key, macs=credentials.macs)
        async with self._save_lock:
            await asyncio.to_thread(self._storage.save, list(self._tvs.values()))
