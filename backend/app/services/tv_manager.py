import asyncio
import functools
import logging
import uuid
from collections.abc import Callable
from dataclasses import replace

from app.domain.controller import StateCallback, TVControllerInterface
from app.domain.errors import TVAlreadyRegisteredError, TVError, TVNotFoundError, TVPairingRequiredError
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
        self._unsubscribe: dict[str, Callable[[], None]] = {}
        self._supervisors: dict[str, asyncio.Task[None]] = {}
        self._save_lock = asyncio.Lock()

    async def start(self) -> None:
        for tv in await asyncio.to_thread(self._storage.load):
            self._tvs[tv.id] = tv
            self._subscribers[tv.id] = []
            self._attach(tv)
            self._start_supervisor(tv.id)

    async def stop(self) -> None:
        for tv_id in list(self._controllers):
            await self._detach(tv_id)

    def list_tvs(self) -> list[StoredTV]:
        return list(self._tvs.values())

    def get_controller(self, tv_id: str) -> TVControllerInterface:
        self._get_tv(tv_id)
        return self._controllers[tv_id]

    def get_state(self, tv_id: str) -> TVState:
        return replace(self.get_controller(tv_id).get_state(), connection=self._connection[tv_id])

    def subscribe(self, tv_id: str, callback: StateCallback) -> Callable[[], None]:
        self._get_tv(tv_id)
        subscribers = self._subscribers[tv_id]
        subscribers.append(callback)
        return lambda: subscribers.remove(callback)

    async def add_tv(self, name: str, host: str) -> StoredTV:
        if any(tv.host == host for tv in self._tvs.values()):
            raise TVAlreadyRegisteredError()
        tv = StoredTV(id=uuid.uuid4().hex[:8], name=name, host=host)
        self._tvs[tv.id] = tv
        self._subscribers[tv.id] = []
        await self._save()
        self._attach(tv)
        self._start_supervisor(tv.id)
        return tv

    async def remove_tv(self, tv_id: str) -> None:
        self._get_tv(tv_id)
        await self._detach(tv_id)
        del self._tvs[tv_id]
        del self._subscribers[tv_id]
        del self._connection[tv_id]
        await self._save()

    async def pair(self, tv_id: str) -> StoredTV:
        tv = self._get_tv(tv_id)
        await self._detach(tv_id)
        # Sem key a TV mostra o pedido de pareamento; a key antiga só some se o novo pareamento der certo
        controller = self._attach(replace(tv, client_key=None))
        await self._set_connection(tv_id, ConnectionStatus.CONNECTING)
        try:
            await controller.connect()
        except TVError:
            await self._detach(tv_id)
            self._attach(tv)
            self._start_supervisor(tv_id)
            raise
        await self._save_credentials(tv_id)
        self._start_supervisor(tv_id)
        return self._tvs[tv_id]

    def _get_tv(self, tv_id: str) -> StoredTV:
        tv = self._tvs.get(tv_id)
        if tv is None:
            raise TVNotFoundError()
        return tv

    def _attach(self, tv: StoredTV) -> TVControllerInterface:
        controller = self._factory(tv)
        self._controllers[tv.id] = controller
        self._connection[tv.id] = ConnectionStatus.OFFLINE
        self._unsubscribe[tv.id] = controller.subscribe(functools.partial(self._notify, tv.id))
        return controller

    async def _detach(self, tv_id: str) -> None:
        task = self._supervisors.pop(tv_id, None)
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        self._unsubscribe.pop(tv_id)()
        await self._controllers[tv_id].disconnect()
        del self._controllers[tv_id]

    def _start_supervisor(self, tv_id: str) -> None:
        self._supervisors[tv_id] = asyncio.create_task(self._supervise(tv_id))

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
        await self._save()

    async def _save(self) -> None:
        async with self._save_lock:
            await asyncio.to_thread(self._storage.save, list(self._tvs.values()))
