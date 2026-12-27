import queue
import socket
import sys
from pathlib import Path

import pytest

import server
from server import MONITOR_LINE, ServerEvents, ServerProcess, ServerStatus, build_commands, port_in_use

# Imita o backend: avisa que subiu, escreve com acento e deixa um processo filho segurando a porta
FAKE_BACKEND = """
import os, subprocess, sys
port = os.environ["FAKE_PORT"]
child = "import socket,time; s=socket.socket(); s.bind(('127.0.0.1', %s)); s.listen(); time.sleep(60)" % port
process = subprocess.Popen([sys.executable, "-c", child])
print("nível " + os.environ["SMART_TV_LOG_LEVEL"])
print("Uvicorn running on http://0.0.0.0")
process.wait()
"""


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


def wait_for(events: ServerEvents, expected: str) -> list[str]:
    seen: list[str] = []
    while not seen or seen[-1] != expected:
        seen.append(events.get(timeout=15))
    return seen


@pytest.fixture
def backend(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "app" / "static").mkdir(parents=True)
    (tmp_path / "app" / "static" / "index.html").touch()
    (tmp_path / "app" / "__main__.py").write_text(FAKE_BACKEND, encoding="utf-8")
    monkeypatch.setattr(server, "venv_python", lambda _: Path(sys.executable))
    return tmp_path


def test_start_and_stop_frees_the_port(backend: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    port = free_port()
    monkeypatch.setenv("FAKE_PORT", str(port))
    events: ServerEvents = queue.Queue()
    process = ServerProcess(events)

    process.start(backend, port)
    started = wait_for(events, ServerStatus.RUNNING)
    while not port_in_use(port):
        pass
    process.stop()
    wait_for(events, ServerStatus.STOPPED)

    assert "nível INFO" in started
    assert not port_in_use(port)


def test_refuses_to_start_with_busy_port(backend: Path) -> None:
    events: ServerEvents = queue.Queue()
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        ServerProcess(events).start(backend, other.getsockname()[1])

        seen = wait_for(events, ServerStatus.STOPPED)

    assert "já está em uso" in seen[0]
    assert ServerStatus.RUNNING not in seen


def test_front_is_built_only_when_missing(tmp_path: Path) -> None:
    backend_dir, frontend = tmp_path / "backend", tmp_path / "frontend"

    assert build_commands(backend_dir, "npm") == [(["npm", "ci"], frontend), (["npm", "run", "build"], frontend)]
    (frontend / "node_modules").mkdir(parents=True)
    assert build_commands(backend_dir, "npm") == [(["npm", "run", "build"], frontend)]

    (backend_dir / "app" / "static").mkdir(parents=True)
    (backend_dir / "app" / "static" / "index.html").touch()
    assert build_commands(backend_dir, "npm") == []


def test_only_local_monitor_requests_are_hidden() -> None:
    assert MONITOR_LINE.search('INFO:     127.0.0.1:5000 - "GET /api/tvs HTTP/1.1" 200 OK')
    assert not MONITOR_LINE.search('INFO:     192.168.0.20:5000 - "GET /api/tvs HTTP/1.1" 200 OK')
