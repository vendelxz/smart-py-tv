from pathlib import Path

import pytest

from app.adapters import ssdp
from app.adapters.ssdp import SEARCH_TARGET, parse_description, parse_location
from app.domain.models import DiscoveredTV

LG_RESPONSE = (
    "HTTP/1.1 200 OK\r\n"
    "Location: http://192.168.0.110:1052/\r\n"
    "Server: WebOS/4.1.0 UPnP/1.0\r\n"
    f"ST: {SEARCH_TARGET}\r\n\r\n"
)

DESCRIPTION = b"""<?xml version="1.0"?>
<root xmlns="urn:schemas-upnp-org:device-1-0"><device>
<friendlyName>[LG] webOS TV MT49S</friendlyName><modelName>LG Smart TV</modelName>
<modelNumber>28MT49S-PSS</modelNumber></device></root>"""


def test_parse_location_from_lg_response() -> None:
    assert parse_location(LG_RESPONSE) == "http://192.168.0.110:1052/"


def test_parse_location_ignores_other_devices() -> None:
    assert parse_location(LG_RESPONSE.replace(SEARCH_TARGET, "upnp:rootdevice")) is None


def test_parse_description() -> None:
    assert parse_description(DESCRIPTION) == ("[LG] webOS TV MT49S", "28MT49S-PSS")


async def test_describe_reads_name_and_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ssdp, "_read_description", lambda location: DESCRIPTION)

    tv = await ssdp._describe("192.168.0.110", "http://192.168.0.110:1052/")

    assert tv == DiscoveredTV(host="192.168.0.110", name="[LG] webOS TV MT49S", model="28MT49S-PSS")


async def test_describe_falls_back_to_host_on_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(location: str) -> bytes:
        raise OSError("recusado")

    monkeypatch.setattr(ssdp, "_read_description", fail)

    assert await ssdp._describe("192.168.0.110", "http://192.168.0.110:1052/") == DiscoveredTV(
        host="192.168.0.110", name="192.168.0.110"
    )


async def test_describe_ignores_location_of_other_host(tmp_path: Path) -> None:
    tv = await ssdp._describe("192.168.0.110", (tmp_path / "x.xml").as_uri())

    assert tv == DiscoveredTV(host="192.168.0.110", name="192.168.0.110")
