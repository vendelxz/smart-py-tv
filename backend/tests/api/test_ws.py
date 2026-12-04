from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession

from tests.api.conftest import FakeFactory, connection_of, wait_until

Message = dict[str, Any]


def receive_until(ws: WebSocketTestSession, done: Callable[[Message], bool]) -> list[Message]:
    received: list[Message] = []
    while not received or not done(received[-1]):
        received.append(ws.receive_json())
    return received


def select_sala(client: TestClient, ws: WebSocketTestSession) -> list[Message]:
    wait_until(lambda: connection_of(client, "sala") == "connected")
    ws.send_json({"type": "select_tv", "tv_id": "sala"})
    return receive_until(ws, lambda m: m["type"] == "inputs")


def test_select_tv_sends_full_state(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        state, apps, inputs = select_sala(client, ws)

    assert state == {
        "type": "state",
        "tv_id": "sala",
        "connection": "connected",
        "power": "on",
        "volume": 10,
        "muted": False,
        "current_app": None,
        "input": None,
    }
    assert apps == {"type": "apps", "tv_id": "sala", "apps": [{"id": "netflix", "title": "Netflix", "icon": None}]}
    assert inputs == {"type": "inputs", "tv_id": "sala", "inputs": [{"id": "HDMI_1", "label": "HDMI 1"}]}


def test_nav_is_acked(client: TestClient, factory: FakeFactory) -> None:
    with client.websocket_connect("/ws") as ws:
        select_sala(client, ws)
        ws.send_json({"type": "nav", "id": 1, "key": "UP"})

        assert ws.receive_json() == {"type": "ack", "id": 1}
    assert factory.last.sent == ["UP"]


def test_volume_change_pushes_only_state(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        select_sala(client, ws)
        ws.send_json({"type": "volume", "id": 2, "action": "set", "level": 20})

        received = receive_until(ws, lambda m: m["type"] == "ack")

    assert [m["type"] for m in received] == ["state", "ack"]
    assert received[0]["volume"] == 20


def test_invalid_message_keeps_connection(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        select_sala(client, ws)
        ws.send_json({"type": "nav", "id": 3, "key": "SIDEWAYS"})
        error = ws.receive_json()
        ws.send_text("isso não é json")
        not_json = ws.receive_json()
        ws.send_json({"type": "volume", "id": 4, "action": "set"})
        missing_level = ws.receive_json()
        ws.send_json({"type": "nav", "id": 5, "key": "DOWN"})

        assert ws.receive_json() == {"type": "ack", "id": 5}

    assert error == {"type": "error", "id": 3, "code": "invalid_message", "message": "Mensagem inválida"}
    assert not_json["id"] is None
    assert missing_level["id"] == 4


def test_command_without_tv_selected(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "nav", "id": 1, "key": "UP"})

        assert ws.receive_json()["code"] == "no_tv_selected"


def test_select_unknown_tv(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "select_tv", "tv_id": "cozinha"})

        assert ws.receive_json() == {
            "type": "error",
            "id": None,
            "code": "tv_not_found",
            "message": "TV não encontrada",
        }


def test_command_with_tv_offline(client: TestClient, factory: FakeFactory) -> None:
    with client.websocket_connect("/ws") as ws:
        select_sala(client, ws)
        assert client.portal is not None
        client.portal.call(factory.last.simulate_drop)
        receive_until(ws, lambda m: m["type"] == "state" and m["connection"] != "connected")
        ws.send_json({"type": "nav", "id": 6, "key": "UP"})

        error = receive_until(ws, lambda m: m["type"] == "error")[-1]

    assert error["id"] == 6
    assert error["code"] == "tv_offline"
