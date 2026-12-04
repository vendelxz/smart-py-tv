import asyncio
import functools
import json
from collections.abc import Callable

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.api.deps import ManagerDep
from app.api.messages import (
    AckMessage,
    AppMessage,
    AppsMessage,
    CommandMessage,
    ErrorMessage,
    InputMessage,
    InputsMessage,
    MediaMessage,
    MuteMessage,
    NavMessage,
    PowerMessage,
    SelectTVMessage,
    ServerMessage,
    StateMessage,
    VolumeMessage,
    client_message_adapter,
)
from app.domain.controller import TVControllerInterface
from app.domain.errors import TVError
from app.domain.models import TVState
from app.services.tv_manager import TVManager

router = APIRouter()


@router.websocket("/ws")
async def tv_socket(websocket: WebSocket, manager: ManagerDep) -> None:
    await websocket.accept()
    await RemoteSession(websocket, manager).run()


class RemoteSession:
    def __init__(self, websocket: WebSocket, manager: TVManager) -> None:
        self._websocket = websocket
        self._manager = manager
        # Fila única de saída: estado vindo da TV e acks não disputam o socket
        self._outbox: asyncio.Queue[ServerMessage] = asyncio.Queue()
        self._tv_id: str | None = None
        self._unsubscribe: Callable[[], None] | None = None
        self._last_sent: dict[str, ServerMessage] = {}

    async def run(self) -> None:
        writer = asyncio.create_task(self._write())
        try:
            while True:
                await self._handle(await self._websocket.receive_text())
        except WebSocketDisconnect:
            pass
        finally:
            if self._unsubscribe is not None:
                self._unsubscribe()
            writer.cancel()
            await asyncio.gather(writer, return_exceptions=True)

    async def _write(self) -> None:
        while True:
            message = await self._outbox.get()
            await self._websocket.send_text(message.model_dump_json())

    async def _handle(self, raw: str) -> None:
        try:
            message = client_message_adapter.validate_json(raw)
        except ValidationError:
            self._outbox.put_nowait(
                ErrorMessage(id=extract_id(raw), code="invalid_message", message="Mensagem inválida")
            )
            return

        if isinstance(message, SelectTVMessage):
            self._select(message.tv_id)
            return
        if self._tv_id is None:
            self._outbox.put_nowait(
                ErrorMessage(id=message.id, code="no_tv_selected", message="Nenhuma TV selecionada")
            )
            return

        try:
            await run_command(self._manager.get_controller(self._tv_id), message)
        except TVError as err:
            self._outbox.put_nowait(ErrorMessage(id=message.id, code=err.code, message=str(err)))
        else:
            self._outbox.put_nowait(AckMessage(id=message.id))

    def _select(self, tv_id: str) -> None:
        try:
            state = self._manager.get_state(tv_id)
        except TVError as err:
            self._outbox.put_nowait(ErrorMessage(code=err.code, message=str(err)))
            return
        if self._unsubscribe is not None:
            self._unsubscribe()
        self._tv_id = tv_id
        self._last_sent.clear()
        self._unsubscribe = self._manager.subscribe(tv_id, functools.partial(self._on_state, tv_id))
        self._push_state(tv_id, state)

    async def _on_state(self, tv_id: str, state: TVState) -> None:
        if tv_id == self._tv_id:
            self._push_state(tv_id, state)

    def _push_state(self, tv_id: str, state: TVState) -> None:
        messages: list[ServerMessage] = [
            StateMessage.from_state(tv_id, state),
            AppsMessage.from_state(tv_id, state),
            InputsMessage.from_state(tv_id, state),
        ]
        # A TV dispara atualização por qualquer mudança interna; só vai ao front o que mudou
        for message in messages:
            if self._last_sent.get(message.type) != message:
                self._last_sent[message.type] = message
                self._outbox.put_nowait(message)


def extract_id(raw: str) -> int | None:
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    command_id = data.get("id") if isinstance(data, dict) else None
    return command_id if isinstance(command_id, int) and not isinstance(command_id, bool) else None


async def run_command(controller: TVControllerInterface, message: CommandMessage) -> None:
    match message:
        case NavMessage(key=key):
            await controller.send_navigation(key)
        case VolumeMessage(action="set", level=int() as level):
            await controller.set_volume(level)
        case VolumeMessage(action="up"):
            await controller.volume_up()
        case VolumeMessage(action="down"):
            await controller.volume_down()
        case MuteMessage(muted=muted):
            await controller.set_mute(muted)
        case MediaMessage(action=action):
            await controller.media(action)
        case PowerMessage(action="on"):
            await controller.power_on()
        case PowerMessage(action="off"):
            await controller.power_off()
        case AppMessage(app_id=app_id):
            await controller.launch_app(app_id)
        case InputMessage(input_id=input_id):
            await controller.set_input(input_id)
