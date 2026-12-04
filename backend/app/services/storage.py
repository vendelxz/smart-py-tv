import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class StoredTV:
    id: str
    name: str
    host: str
    client_key: str | None = None
    macs: dict[str, str] = field(default_factory=dict)


class ConfigStorage:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> list[StoredTV]:
        if not self._path.exists():
            return []
        data = json.loads(self._path.read_text(encoding="utf-8"))
        return [
            StoredTV(
                id=tv["id"],
                name=tv.get("name", tv["id"]),
                host=tv["host"],
                client_key=tv.get("client_key"),
                macs=tv.get("macs", {}),
            )
            for tv in data.get("tvs", [])
        ]

    def save(self, tvs: list[StoredTV]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"tvs": [asdict(tv) for tv in tvs]}, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self._path)
