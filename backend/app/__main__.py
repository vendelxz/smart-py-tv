import logging

import uvicorn

from app.main import create_default_app
from app.settings import load_settings

settings = load_settings()
logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
uvicorn.run(create_default_app(), host=settings.host, port=settings.port, log_level=settings.log_level.lower())
