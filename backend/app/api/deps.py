from typing import Annotated, cast

from fastapi import Depends
from starlette.requests import HTTPConnection

from app.services.tv_manager import TVManager


def get_manager(connection: HTTPConnection) -> TVManager:
    return cast(TVManager, connection.app.state.manager)


ManagerDep = Annotated[TVManager, Depends(get_manager)]
