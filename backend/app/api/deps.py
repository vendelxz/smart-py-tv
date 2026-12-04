from typing import Annotated, cast

from fastapi import Depends
from starlette.requests import HTTPConnection

from app.domain.controller import Discoverer
from app.services.tv_manager import TVManager


def get_manager(connection: HTTPConnection) -> TVManager:
    return cast(TVManager, connection.app.state.manager)


def get_discoverer(connection: HTTPConnection) -> Discoverer:
    return cast(Discoverer, connection.app.state.discoverer)


ManagerDep = Annotated[TVManager, Depends(get_manager)]
DiscovererDep = Annotated[Discoverer, Depends(get_discoverer)]
