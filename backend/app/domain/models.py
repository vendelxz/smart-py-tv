from dataclasses import dataclass, field
from enum import StrEnum


class NavKey(StrEnum):
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    ENTER = "ENTER"
    BACK = "BACK"
    HOME = "HOME"


class MediaAction(StrEnum):
    PLAY = "PLAY"
    PAUSE = "PAUSE"
    STOP = "STOP"
    REWIND = "REWIND"
    FAST_FORWARD = "FAST_FORWARD"


class ConnectionStatus(StrEnum):
    CONNECTING = "connecting"
    CONNECTED = "connected"
    OFFLINE = "offline"
    PAIRING_REQUIRED = "pairing_required"


class PowerStatus(StrEnum):
    ON = "on"
    OFF = "off"


@dataclass(frozen=True)
class TVApp:
    id: str
    title: str
    icon: str | None = None


@dataclass(frozen=True)
class TVInput:
    id: str
    label: str


@dataclass(frozen=True)
class DiscoveredTV:
    host: str
    name: str
    model: str | None = None


@dataclass(frozen=True)
class TVCredentials:
    client_key: str | None
    macs: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class TVState:
    connection: ConnectionStatus = ConnectionStatus.OFFLINE
    power: PowerStatus = PowerStatus.OFF
    volume: int | None = None
    muted: bool | None = None
    current_app: str | None = None
    input: str | None = None
    apps: tuple[TVApp, ...] = ()
    inputs: tuple[TVInput, ...] = ()
