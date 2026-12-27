from pathlib import Path

from settings import DEFAULT_BACKEND_DIR, backend_problem, load_backend_dir, save_backend_dir, venv_python


def test_backend_dir_is_remembered(tmp_path: Path) -> None:
    config = tmp_path / "launcher" / "launcher.json"

    assert load_backend_dir(config) == DEFAULT_BACKEND_DIR
    save_backend_dir(tmp_path / "backend", config)

    assert load_backend_dir(config) == tmp_path / "backend"


def test_backend_dir_needs_app_and_venv(tmp_path: Path) -> None:
    assert "app\\__main__.py" in str(backend_problem(tmp_path))

    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "__main__.py").touch()
    assert "Venv" in str(backend_problem(tmp_path))

    venv_python(tmp_path).parent.mkdir(parents=True)
    venv_python(tmp_path).touch()
    assert backend_problem(tmp_path) is None
