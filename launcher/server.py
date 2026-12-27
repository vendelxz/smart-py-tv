import os
import queue
import re
import shutil
import socket
import subprocess
import threading
from enum import StrEnum
from pathlib import Path

from settings import venv_python

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# Consultas do próprio launcher; as do celular vêm de outro IP e continuam no log
MONITOR_LINE = re.compile(r'127\.0\.0\.1:\d+ - "GET /api/tvs HTTP')


class ServerStatus(StrEnum):
    STOPPED = "stopped"
    BUILDING = "building"
    STARTING = "starting"
    RUNNING = "running"


ServerEvents = queue.Queue[str | ServerStatus]


def server_port() -> int:
    return int(os.environ.get("SMART_TV_PORT", "8000"))


def port_in_use(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def has_front_build(backend_dir: Path) -> bool:
    return (backend_dir / "app" / "static" / "index.html").is_file()


def build_commands(backend_dir: Path, npm: str) -> list[tuple[list[str], Path]]:
    if has_front_build(backend_dir):
        return []
    frontend = backend_dir.parent / "frontend"
    commands = [] if (frontend / "node_modules").is_dir() else [([npm, "ci"], frontend)]
    return [*commands, ([npm, "run", "build"], frontend)]


class ServerProcess:
    """Gera o build se faltar e roda o backend, publicando linhas de log e mudanças de status."""

    def __init__(self, events: ServerEvents) -> None:
        self._events = events
        self._lock = threading.Lock()
        self._stopping = threading.Event()
        self._process: subprocess.Popen[str] | None = None

    def start(self, backend_dir: Path, port: int) -> None:
        self._stopping.clear()
        threading.Thread(target=self._run, args=(backend_dir, port), daemon=True).start()

    def stop(self) -> None:
        with self._lock:
            self._stopping.set()
            process = self._process
        if process is not None and process.poll() is None:
            # O python do venv e o npm criam processos filhos; matar só o pai deixa a porta presa
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, creationflags=NO_WINDOW
            )

    def _run(self, backend_dir: Path, port: int) -> None:
        try:
            self._serve(backend_dir, port)
        except OSError as err:
            self._events.put(f"Falha ao executar: {err}")
        finally:
            self._events.put(ServerStatus.STOPPED)

    def _serve(self, backend_dir: Path, port: int) -> None:
        if port_in_use(port):
            self._events.put(f"A porta {port} já está em uso. Feche o outro servidor (ou o .bat) antes de iniciar.")
            return

        if not has_front_build(backend_dir):
            npm = shutil.which("npm")
            if npm is None:
                self._events.put("npm não encontrado. Instale o Node.js para gerar o build do front.")
                return
            self._events.put(ServerStatus.BUILDING)
            self._events.put("Build do front não encontrado, gerando...")
            for command, cwd in build_commands(backend_dir, npm):
                if self._execute(command, cwd) != 0:
                    if not self._stopping.is_set():
                        self._events.put("Falha ao gerar o build do front.")
                    return

        self._events.put(ServerStatus.STARTING)
        code = self._execute([str(venv_python(backend_dir)), "-m", "app"], backend_dir)
        if code and not self._stopping.is_set():
            self._events.put(f"O servidor encerrou com erro (código {code}).")

    def _execute(self, command: list[str], cwd: Path) -> int | None:
        env = {**os.environ, "SMART_TV_LOG_LEVEL": "INFO", "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1"}
        with self._lock:
            if self._stopping.is_set():
                return None
            process = self._process = subprocess.Popen(
                command,
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=NO_WINDOW,
            )
        with process:
            assert process.stdout is not None
            for raw in process.stdout:
                line = raw.rstrip()
                if "Uvicorn running on" in line:
                    self._events.put(ServerStatus.RUNNING)
                if not MONITOR_LINE.search(line):
                    self._events.put(line)
        return process.returncode
