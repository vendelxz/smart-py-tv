import asyncio
import logging
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

from app.domain.models import DiscoveredTV

logger = logging.getLogger(__name__)

SSDP_ADDRESS = ("239.255.255.250", 1900)
SEARCH_TARGET = "urn:lge-com:service:webos-second-screen:1"
SEARCH_SECONDS = 3.0
SEARCH_REPEATS = 2
DESCRIPTION_TIMEOUT = 2.0
DESCRIPTION_MAX_BYTES = 65536

M_SEARCH = (
    "M-SEARCH * HTTP/1.1\r\n"
    f"HOST: {SSDP_ADDRESS[0]}:{SSDP_ADDRESS[1]}\r\n"
    'MAN: "ssdp:discover"\r\n'
    "MX: 2\r\n"
    f"ST: {SEARCH_TARGET}\r\n\r\n"
).encode()


def parse_location(response: str) -> str | None:
    headers: dict[str, str] = {}
    for line in response.split("\r\n")[1:]:
        name, sep, value = line.partition(":")
        if sep:
            headers[name.strip().lower()] = value.strip()
    if headers.get("st") != SEARCH_TARGET:
        return None
    return headers.get("location")


def parse_description(xml: bytes) -> tuple[str | None, str | None]:
    root = ET.fromstring(xml)
    fields = {element.tag.rsplit("}", 1)[-1]: (element.text or "").strip() for element in root.iter()}
    return fields.get("friendlyName") or None, fields.get("modelNumber") or fields.get("modelName") or None


class _SearchProtocol(asyncio.DatagramProtocol):
    def __init__(self) -> None:
        self.locations: dict[str, str] = {}

    def datagram_received(self, data: bytes, addr: tuple[str | int, ...]) -> None:
        location = parse_location(data.decode(errors="ignore"))
        if location is not None:
            self.locations[str(addr[0])] = location


def _read_description(location: str) -> bytes:
    with urllib.request.urlopen(location, timeout=DESCRIPTION_TIMEOUT) as response:
        body: bytes = response.read(DESCRIPTION_MAX_BYTES)
        return body


async def _describe(host: str, location: str) -> DiscoveredTV:
    # Só segue o Location se ele aponta para quem respondeu, nunca para outro endereço
    if urlsplit(location).hostname != host:
        return DiscoveredTV(host=host, name=host)
    try:
        name, model = parse_description(await asyncio.to_thread(_read_description, location))
    except (OSError, ET.ParseError):
        logger.info("Sem descrição UPnP para %s", host)
        return DiscoveredTV(host=host, name=host)
    return DiscoveredTV(host=host, name=name or host, model=model)


async def discover_tvs() -> list[DiscoveredTV]:
    loop = asyncio.get_running_loop()
    transport, protocol = await loop.create_datagram_endpoint(_SearchProtocol, local_addr=("0.0.0.0", 0))
    try:
        # UDP perde pacote; repetir o M-SEARCH aumenta a chance de a TV responder
        for _ in range(SEARCH_REPEATS):
            transport.sendto(M_SEARCH, SSDP_ADDRESS)
            await asyncio.sleep(SEARCH_SECONDS / SEARCH_REPEATS)
    finally:
        transport.close()
    return list(await asyncio.gather(*(_describe(host, loc) for host, loc in protocol.locations.items())))
