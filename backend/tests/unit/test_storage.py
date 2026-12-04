from pathlib import Path

from app.services.storage import ConfigStorage, StoredTV


def test_missing_file_is_empty(tmp_path: Path) -> None:
    assert ConfigStorage(tmp_path / "config.json").load() == []


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    storage = ConfigStorage(tmp_path / "data" / "config.json")
    tvs = [StoredTV(id="sala", name="TV da sala", host="192.168.0.110", client_key="k", macs={"wifi": "aa"})]

    storage.save(tvs)

    assert storage.load() == tvs
    assert not (tmp_path / "data" / "config.tmp").exists()


def test_load_file_written_by_validate_script(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"tvs": [{"id": "sala", "host": "192.168.0.110"}]}', encoding="utf-8")

    assert ConfigStorage(path).load() == [StoredTV(id="sala", name="sala", host="192.168.0.110")]
