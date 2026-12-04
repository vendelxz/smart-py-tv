import argparse
import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any

from aiowebostv import WebOsClient, WebOsTvConnectionError, WebOsTvPairError

CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "config.json"
POWER_OFF_WAIT = 15
RECONNECT_WINDOW = 30
RECONNECT_INTERVAL = 2


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {"tvs": []}
    config: dict[str, Any] = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return config


def save_config(config: dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, CONFIG_PATH)


def find_tv(config: dict[str, Any], host: str) -> dict[str, Any] | None:
    return next((tv for tv in config["tvs"] if tv["host"] == host), None)


def store_pairing(config: dict[str, Any], tv_id: str, client: WebOsClient) -> dict[str, Any]:
    tv = find_tv(config, client.host)
    if tv is None:
        tv = {"id": tv_id, "host": client.host}
        config["tvs"].append(tv)
    tv["name"] = client.tv_info.system.get("modelName", tv.get("name", tv_id))
    tv["client_key"] = client.client_key
    tv["macs"] = client.mac_addresses or tv.get("macs", {})
    save_config(config)
    return tv


async def confirm(prompt: str) -> bool:
    answer = await asyncio.to_thread(input, f"{prompt} [Enter para seguir, n para pular] ")
    return answer.strip().lower() != "n"


def print_info(client: WebOsClient) -> None:
    system = client.tv_info.system
    software = client.tv_info.software
    state = client.tv_state
    print(f"Modelo: {system.get('modelName')}")
    print(f"webOS: {software.get('product_name')} {software.get('major_ver')}.{software.get('minor_ver')}")
    print(f"MACs: {client.mac_addresses or 'não informados pela TV'}")
    print(f"Ligada: {state.is_on}  Tela ligada: {state.is_screen_on}")
    print(f"Volume: {state.volume}  Mudo: {state.muted}")
    print(f"App atual: {state.current_app_id}")
    print(f"Apps: {len(state.apps)}  Entradas: {len(state.inputs)}")


async def run_commands(client: WebOsClient, app_id: str) -> None:
    if await confirm("Testar volume +1 e -1?"):
        await client.volume_up()
        await asyncio.sleep(1)
        await client.volume_down()
    if await confirm("Testar botão HOME?"):
        await client.button("HOME")
    if await confirm(f"Testar abrir o app {app_id}?"):
        await client.launch_app(app_id)


async def run_power_test(client: WebOsClient, macs: dict[str, str]) -> None:
    if not macs:
        print("Sem MAC conhecido, não dá para testar Wake-on-LAN.")
        return
    if not await confirm("Desligar a TV e tentar religar por Wake-on-LAN?"):
        return

    await client.power_off()
    print(f"Desligando. Esperando {POWER_OFF_WAIT} s...")
    await asyncio.sleep(POWER_OFF_WAIT)
    await client.disconnect()

    await client.turn_on(macs.values())
    print(f"Wake-on-LAN enviado. Tentando conectar por até {RECONNECT_WINDOW} s...")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + RECONNECT_WINDOW
    while loop.time() < deadline:
        try:
            await client.connect()
        except WebOsTvConnectionError:
            await asyncio.sleep(RECONNECT_INTERVAL)
            continue
        if client.tv_state.is_on:
            print("A TV voltou: Wake-on-LAN funciona.")
            return
        # Conectou em standby: a TV acordou a rede mas não a tela
        print("Conectou com a TV em standby. Tentando power_on()...")
        await client.power_on()
        return
    print("A TV não respondeu: Wake-on-LAN não ligou essa TV.")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Valida o aiowebostv contra uma TV LG real.")
    parser.add_argument("host", help="IP da TV")
    parser.add_argument("--id", default="sala", help="id da TV no config.json")
    parser.add_argument("--app", default="com.webos.app.browser", help="app para o teste de abrir app")
    parser.add_argument("--power-test", action="store_true", help="desliga e tenta religar via Wake-on-LAN")
    parser.add_argument("--debug", action="store_true", help="log de debug do aiowebostv")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING)
    if args.debug:
        logging.getLogger("aiowebostv").setLevel(logging.DEBUG)

    config = load_config()
    stored = find_tv(config, args.host)
    client = WebOsClient(args.host, client_key=stored["client_key"] if stored else None)

    if stored is None:
        print("Sem pareamento salvo. Aceite o pedido que vai aparecer na TV.")
    try:
        await client.connect()
        tv = store_pairing(config, args.id, client)
        print(f"Conectado. Pareamento salvo em {CONFIG_PATH}")
        print_info(client)
        await run_commands(client, args.app)
        if args.power_test:
            await run_power_test(client, tv["macs"])
    except WebOsTvPairError:
        print("Pareamento recusado ou expirado. Rode de novo e aceite o pedido na TV.")
    except WebOsTvConnectionError as err:
        print(f"Não foi possível conectar na TV: {err}")
    finally:
        await client.disconnect()
        # O WebOsClient cria a sessão aiohttp mas não a fecha no disconnect()
        if client.client_session is not None:
            await client.close_client_session()


if __name__ == "__main__":
    asyncio.run(main())
