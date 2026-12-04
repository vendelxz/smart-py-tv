import argparse
import asyncio
import contextlib
import logging
from pathlib import Path

from app.adapters.lg_webos import LGWebOSAdapter
from app.domain.models import TVState
from app.services.storage import ConfigStorage
from app.services.tv_manager import TVManager

CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "config.json"


async def main(seconds: float | None) -> None:
    storage = ConfigStorage(CONFIG_PATH)
    manager = TVManager(storage, lambda tv: LGWebOSAdapter(tv.host, tv.client_key, tv.macs))
    await manager.start()

    for tv in storage.load():

        async def show(state: TVState, tv_id: str = tv.id) -> None:
            print(
                f"[{tv_id}] {state.connection.value} power={state.power.value} volume={state.volume} "
                f"mudo={state.muted} app={state.current_app} entrada={state.input}"
            )

        manager.subscribe(tv.id, show)

    print("Acompanhando as TVs. Desligue e ligue a TV para ver a reconexão. Ctrl+C para sair.")
    try:
        await asyncio.sleep(seconds if seconds is not None else float("inf"))
    finally:
        await manager.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mostra o estado das TVs cadastradas pelo TVManager.")
    parser.add_argument("--seconds", type=float, help="sai depois desse tempo")
    parser.add_argument("--debug", action="store_true", help="log de debug do aiowebostv")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    if args.debug:
        logging.getLogger("aiowebostv").setLevel(logging.DEBUG)
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(main(args.seconds))
