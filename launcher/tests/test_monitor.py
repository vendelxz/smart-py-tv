import json
import threading
from http import HTTPStatus

from websockets.http11 import Request, Response
from websockets.sync.server import ServerConnection, serve

from monitor import StateMonitor, TVView, choose_tv, describe

TVS = [
    {"id": "quarto", "name": "TV do quarto", "connection": "offline"},
    {"id": "sala", "name": "TV da sala", "connection": "connected"},
]
MESSAGES = [
    {
        "type": "state",
        "tv_id": "sala",
        "connection": "connected",
        "power": "on",
        "volume": 15,
        "muted": False,
        "current_app": "netflix",
        "input": None,
    },
    {"type": "apps", "tv_id": "sala", "apps": [{"id": "netflix", "title": "Netflix", "icon": None}]},
]


def answer_tvs(connection: ServerConnection, request: Request) -> Response | None:
    return connection.respond(HTTPStatus.OK, json.dumps(TVS)) if request.path == "/api/tvs" else None


def answer_socket(connection: ServerConnection) -> None:
    assert json.loads(connection.recv()) == {"type": "select_tv", "tv_id": "sala"}
    for message in MESSAGES:
        connection.send(json.dumps(message))
    for _ in connection:
        pass


def test_monitor_follows_the_connected_tv() -> None:
    with serve(answer_socket, "127.0.0.1", 0, process_request=answer_tvs) as fake:
        threading.Thread(target=fake.serve_forever, daemon=True).start()
        monitor = StateMonitor(fake.socket.getsockname()[1])
        monitor.start()

        views = [monitor.updates.get(timeout=10) for _ in range(3)]
        monitor.stop()
        fake.shutdown()

    assert views[-1] == TVView("TV da sala", "connected", "on", 15, False, "Netflix", None)


def test_describe_hides_stale_details_when_not_connected() -> None:
    offline = TVView("TV", "offline", "on", 15, False, "Netflix")

    assert describe(offline) == ("TV: desligada ou fora da rede", "")
    assert describe(TVView("TV", "connected", "on", 0, True, "YouTube", "HDMI 1")) == (
        "TV: conectada e ligada",
        "Volume 0  |  mudo: sim  |  app: YouTube  |  entrada: HDMI 1",
    )


def test_choose_tv_without_registered_tvs() -> None:
    assert choose_tv([]) is None
    assert choose_tv(TVS[:1]) == TVS[0]
