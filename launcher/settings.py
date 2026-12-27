import json
import os
from pathlib import Path

# Fora da pasta do exe: o onefile extrai em pasta temporária e o exe pode ser movido
CONFIG_PATH = Path(os.environ.get("APPDATA", Path.home())) / "smart-py-tv" / "launcher.json"
DEFAULT_BACKEND_DIR = Path.home() / "Desktop" / "Git Projects" / "smart-py-tv" / "backend"


def load_backend_dir(config_path: Path = CONFIG_PATH) -> Path:
    try:
        return Path(json.loads(config_path.read_text(encoding="utf-8"))["backend_dir"])
    except (OSError, ValueError, KeyError, TypeError):
        return DEFAULT_BACKEND_DIR


def save_backend_dir(backend_dir: Path, config_path: Path = CONFIG_PATH) -> None:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps({"backend_dir": str(backend_dir)}), encoding="utf-8")


def venv_python(backend_dir: Path) -> Path:
    return backend_dir / ".venv" / "Scripts" / "python.exe"


def backend_problem(backend_dir: Path) -> str | None:
    if not (backend_dir / "app" / "__main__.py").is_file():
        return f"{backend_dir} não é a pasta backend do smart-py-tv (falta app\\__main__.py)"
    if not venv_python(backend_dir).is_file():
        return f"Venv não encontrado em {backend_dir}\\.venv. Crie o venv e instale o backend (ver README)"
    return None
