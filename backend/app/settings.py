import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "config.json"


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    config_path: Path
    log_level: str


def load_settings() -> Settings:
    return Settings(
        host=os.environ.get("SMART_TV_HOST", "0.0.0.0"),
        port=int(os.environ.get("SMART_TV_PORT", "8000")),
        config_path=Path(os.environ.get("SMART_TV_CONFIG", DEFAULT_CONFIG_PATH)),
        log_level=os.environ.get("SMART_TV_LOG_LEVEL", "INFO"),
    )
