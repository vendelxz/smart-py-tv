from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter, model_validator

from app.domain.models import ConnectionStatus, MediaAction, NavKey, PowerStatus, TVState

# Do front para o backend


class SelectTVMessage(BaseModel):
    type: Literal["select_tv"]
    tv_id: str


class NavMessage(BaseModel):
    type: Literal["nav"]
    id: int
    key: NavKey


class VolumeMessage(BaseModel):
    type: Literal["volume"]
    id: int
    action: Literal["set", "up", "down"]
    level: int | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def level_required_for_set(self) -> "VolumeMessage":
        if self.action == "set" and self.level is None:
            raise ValueError("level é obrigatório quando action é set")
        return self


class MuteMessage(BaseModel):
    type: Literal["mute"]
    id: int
    muted: bool


class MediaMessage(BaseModel):
    type: Literal["media"]
    id: int
    action: MediaAction


class PowerMessage(BaseModel):
    type: Literal["power"]
    id: int
    action: Literal["on", "off"]


class AppMessage(BaseModel):
    type: Literal["app"]
    id: int
    app_id: str


class InputMessage(BaseModel):
    type: Literal["input"]
    id: int
    input_id: str


CommandMessage = NavMessage | VolumeMessage | MuteMessage | MediaMessage | PowerMessage | AppMessage | InputMessage
ClientMessage = Annotated[SelectTVMessage | CommandMessage, Field(discriminator="type")]
client_message_adapter: TypeAdapter[SelectTVMessage | CommandMessage] = TypeAdapter(ClientMessage)

# Do backend para o front


class AckMessage(BaseModel):
    type: Literal["ack"] = "ack"
    id: int


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    id: int | None = None
    code: str
    message: str


class StateMessage(BaseModel):
    type: Literal["state"] = "state"
    tv_id: str
    connection: ConnectionStatus
    power: PowerStatus
    volume: int | None
    muted: bool | None
    current_app: str | None
    input: str | None

    @classmethod
    def from_state(cls, tv_id: str, state: TVState) -> "StateMessage":
        return cls(
            tv_id=tv_id,
            connection=state.connection,
            power=state.power,
            volume=state.volume,
            muted=state.muted,
            current_app=state.current_app,
            input=state.input,
        )


class AppItem(BaseModel):
    id: str
    title: str
    icon: str | None


class AppsMessage(BaseModel):
    type: Literal["apps"] = "apps"
    tv_id: str
    apps: list[AppItem]

    @classmethod
    def from_state(cls, tv_id: str, state: TVState) -> "AppsMessage":
        return cls(tv_id=tv_id, apps=[AppItem(id=a.id, title=a.title, icon=a.icon) for a in state.apps])


class InputItem(BaseModel):
    id: str
    label: str


class InputsMessage(BaseModel):
    type: Literal["inputs"] = "inputs"
    tv_id: str
    inputs: list[InputItem]

    @classmethod
    def from_state(cls, tv_id: str, state: TVState) -> "InputsMessage":
        return cls(tv_id=tv_id, inputs=[InputItem(id=i.id, label=i.label) for i in state.inputs])


ServerMessage = AckMessage | ErrorMessage | StateMessage | AppsMessage | InputsMessage
