from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.adapters.lg_webos import LGWebOSAdapter
from app.adapters.ssdp import discover_tvs
from app.api import tvs, ws
from app.domain.controller import Discoverer, TVControllerInterface
from app.domain.errors import (
    TVAlreadyRegisteredError,
    TVCommandError,
    TVError,
    TVNotFoundError,
    TVOfflineError,
    TVPairingRequiredError,
)
from app.services.storage import ConfigStorage, StoredTV
from app.services.tv_manager import ControllerFactory, TVManager
from app.settings import load_settings

STATIC_DIR = Path(__file__).resolve().parent / "static"

HTTP_STATUS_BY_ERROR: dict[type[TVError], int] = {
    TVNotFoundError: 404,
    TVAlreadyRegisteredError: 409,
    TVPairingRequiredError: 409,
    TVCommandError: 502,
    TVOfflineError: 503,
}


async def handle_tv_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, TVError)
    status = HTTP_STATUS_BY_ERROR.get(type(exc), 500)
    return JSONResponse(status_code=status, content={"code": exc.code, "message": str(exc)})


def create_app(
    storage: ConfigStorage,
    controller_factory: ControllerFactory,
    static_dir: Path | None = None,
    discoverer: Discoverer = discover_tvs,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        manager = TVManager(storage, controller_factory)
        await manager.start()
        app.state.manager = manager
        try:
            yield
        finally:
            await manager.stop()

    app = FastAPI(title="smart-py-tv", lifespan=lifespan)
    app.state.discoverer = discoverer
    app.include_router(tvs.router)
    app.include_router(ws.router)
    app.add_exception_handler(TVError, handle_tv_error)
    # Montado por último: /api e /ws têm prioridade; sem build do front o backend sobe só com a API
    if static_dir is not None and (static_dir / "index.html").exists():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    return app


def lg_controller(tv: StoredTV) -> TVControllerInterface:
    return LGWebOSAdapter(tv.host, tv.client_key, tv.macs)


def create_default_app() -> FastAPI:
    return create_app(ConfigStorage(load_settings().config_path), lg_controller, STATIC_DIR)
