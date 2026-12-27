import json
import queue
import threading
import time
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
from typing import Any

from websockets.exceptions import WebSocketException
from websockets.sync.client import connect

CONNECTION_LABELS = {
    "connected": "conectada",
    "connecting": "conectando",
    "offline": "desligada ou fora da rede",
    "pairing_required": "precisa parear (use o controle no celular)",
}


@dataclass(frozen=True)
class TVView:
    name: str
    connection: str
    power: str | None = None
    volume: int | None = None
    muted: bool | None = None
    app: str | None = None
    input: str | None = None


def describe(view: TVView) -> tuple[str, str]:
    title = f"{view.name}: {CONNECTION_LABELS.get(view.connection, view.connection)}"
    # Fora de conectada o backend repete o último estado conhecido, que pode estar velho
    if view.connection != "connected":
        return title, ""
    power = "ligada" if view.power == "on" else "em standby"
    volume = "--" if view.volume is None else view.volume
    details = [f"Volume {volume}", f"mudo: {'sim' if view.muted else 'não'}", f"app: {view.app or '--'}"]
    if view.input:
        details.append(f"entrada: {view.input}")
    return f"{title} e {power}", "  |  ".join(details)


def choose_tv(tvs: list[dict[str, Any]]) -> dict[str, Any] | None:
    connected = (tv for tv in tvs if tv["connection"] == "connected")
    return next(connected, tvs[0] if tvs else None)


class TVTracker:
    """Junta as mensagens state, apps e inputs do WebSocket, que chegam separadas."""

    def __init__(self, name: str) -> None:
        self._name = name
        self._state: dict[str, Any] | None = None
        self._apps: dict[str, str] = {}
        self._inputs: dict[str, str] = {}

    def apply(self, message: dict[str, Any]) -> TVView | None:
        match message.get("type"):
            case "state":
                self._state = message
            case "apps":
                self._apps = {app["id"]: app["title"] for app in message["apps"]}
            case "inputs":
                self._inputs = {item["id"]: item["label"] for item in message["inputs"]}
        if self._state is None:
            return None
        app_id, input_id = self._state["current_app"], self._state["input"]
        return TVView(
            name=self._name,
            connection=self._state["connection"],
            power=self._state["power"],
            volume=self._state["volume"],
            muted=self._state["muted"],
            app=self._apps.get(app_id, app_id),
            input=self._inputs.get(input_id, input_id),
        )


class StateMonitor:
    """Acompanha uma TV pela API do backend. Publica None quando não há TV cadastrada."""

    def __init__(self, port: int, interval: float = 5.0) -> None:
        self.updates: queue.Queue[TVView | None] = queue.Queue()
        self._port = port
        self._interval = interval
        self._stopping = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stopping.set()

    def _run(self) -> None:
        while not self._stopping.is_set():
            try:
                tv = choose_tv(self._fetch_tvs())
                if tv is None:
                    self.updates.put(None)
                    self._stopping.wait(self._interval)
                else:
                    self._follow(tv)
            except (OSError, ValueError, HTTPException, WebSocketException):
                # Servidor subindo ou caindo; o status do processo já aparece na janela
                self._stopping.wait(1)

    def _fetch_tvs(self) -> list[dict[str, Any]]:
        # http.client em vez de urllib para não passar pelo proxy do sistema
        connection = HTTPConnection("127.0.0.1", self._port, timeout=5)
        try:
            connection.request("GET", "/api/tvs")
            tvs: list[dict[str, Any]] = json.loads(connection.getresponse().read())
            return tvs
        finally:
            connection.close()

    def _follow(self, tv: dict[str, Any]) -> None:
        tracker = TVTracker(tv["name"])
        self.updates.put(TVView(tv["name"], tv["connection"]))
        with connect(f"ws://127.0.0.1:{self._port}/ws", proxy=None, open_timeout=5) as websocket:
            websocket.send(json.dumps({"type": "select_tv", "tv_id": tv["id"]}))
            next_check = time.monotonic() + self._interval
            while not self._stopping.is_set():
                try:
                    view = tracker.apply(json.loads(websocket.recv(timeout=0.5)))
                except TimeoutError:
                    view = None
                if view is not None:
                    self.updates.put(view)
                if time.monotonic() >= next_check:
                    current = choose_tv(self._fetch_tvs())
                    if current is None or current["id"] != tv["id"]:
                        return
                    next_check = time.monotonic() + self._interval
