from fastapi import APIRouter, Response
from pydantic import BaseModel, Field

from app.api.deps import DiscovererDep, ManagerDep
from app.domain.models import ConnectionStatus
from app.services.storage import StoredTV
from app.services.tv_manager import TVManager

router = APIRouter(prefix="/api")


class TVCreate(BaseModel):
    name: str = Field(min_length=1)
    host: str = Field(min_length=1)


class DiscoveredOut(BaseModel):
    host: str
    name: str
    model: str | None


class TVOut(BaseModel):
    id: str
    name: str
    host: str
    connection: ConnectionStatus


def to_out(manager: TVManager, tv: StoredTV) -> TVOut:
    return TVOut(id=tv.id, name=tv.name, host=tv.host, connection=manager.get_state(tv.id).connection)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/tvs")
async def list_tvs(manager: ManagerDep) -> list[TVOut]:
    return [to_out(manager, tv) for tv in manager.list_tvs()]


@router.get("/tvs/discover")
async def discover_tvs(discoverer: DiscovererDep) -> list[DiscoveredOut]:
    return [DiscoveredOut(host=tv.host, name=tv.name, model=tv.model) for tv in await discoverer()]


@router.post("/tvs", status_code=201)
async def add_tv(body: TVCreate, manager: ManagerDep) -> TVOut:
    return to_out(manager, await manager.add_tv(body.name.strip(), body.host.strip()))


@router.post("/tvs/{tv_id}/pair")
async def pair_tv(tv_id: str, manager: ManagerDep) -> TVOut:
    return to_out(manager, await manager.pair(tv_id))


@router.delete("/tvs/{tv_id}", status_code=204)
async def remove_tv(tv_id: str, manager: ManagerDep) -> Response:
    await manager.remove_tv(tv_id)
    return Response(status_code=204)
