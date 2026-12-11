"""Read camera inventories and validate their fields."""

import ipaddress
import json
import re
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

MAX_CAMERAS = 100
MAX_FILE_BYTES = 1_048_576
FLAGS = ("authentication_enabled", "firmware_current", "remote_access_enabled")
FIELDS = {"name", "url", "location", *FLAGS}
HOST_LABEL = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")


def _normalize_host(hostname):
    if "%" in hostname:
        raise ValueError("Scoped or percent-encoded camera hosts are not supported.")

    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        hostname = hostname.encode("idna").decode("ascii").lower()
        labels = hostname.rstrip(".").split(".")
        if len(hostname) > 253 or any(
            not HOST_LABEL.fullmatch(label) for label in labels
        ):
            raise ValueError("Camera URL contains an invalid hostname.") from None
        return hostname

    if address.is_multicast or address.is_unspecified:
        raise ValueError("Use a specific unicast camera address.")
    if address.version == 6:
        return f"[{address}]"
    return str(address)


def validate_url(value):
    if not isinstance(value, str) or not value or len(value) > 2048:
        raise ValueError(
            "Camera URL must be a nonempty string of at most 2048 characters."
        )

    invalid_characters = any(
        char.isspace() or not char.isprintable() for char in value
    )
    if invalid_characters or "\\" in value:
        raise ValueError(
            "Camera URL must not contain whitespace, control characters, or backslashes."
        )

    try:
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("Use an http:// or https:// camera management URL.")

        if parts.username is not None or parts.password is not None or "@" in parts.netloc:
            raise ValueError("Do not put credentials in camera URLs.")

        if parts.query or parts.fragment or "?" in value or "#" in value:
            raise ValueError("Camera URLs must not contain query strings or fragments.")

        port = parts.port
        hostname = _normalize_host(parts.hostname)
        if port is not None and port < 1:
            raise ValueError("Camera port must be between 1 and 65535.")

        netloc = hostname
        if port is not None:
            netloc += f":{port}"

        path = quote(parts.path or "/", safe="/%:@!$&'()*+,;=-._~")
        return urlunsplit((parts.scheme, netloc, path, "", ""))
    except (UnicodeError, ValueError) as exc:
        raise ValueError(f"Invalid camera URL: {exc}") from exc


def _text(value, field):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ValueError(f"{field} must be a nonempty string of at most 200 characters.")
    if any(not char.isprintable() for char in value):
        raise ValueError(f"{field} contains control characters.")
    return value.strip()


def _validate_camera(item):
    if not isinstance(item, dict) or set(item) - FIELDS:
        raise ValueError("Camera entry has an invalid type or unknown fields.")

    camera = {
        "name": _text(item.get("name"), "Camera name"),
        "url": validate_url(item.get("url")),
    }
    if "location" in item:
        camera["location"] = _text(item["location"], "Location")

    for flag in FLAGS:
        value = item.get(flag)
        # Accept only JSON true/false/null, not numeric 0/1.
        if value is not None and type(value) is not bool:
            raise ValueError(f"{flag} must be true, false, or null.")
        camera[flag] = value

    return camera


def load_inventory(filename):
    with Path(filename).open("rb") as handle:
        content = handle.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise ValueError("Inventory files must be no larger than 1 MiB.")

    try:
        data = json.loads(content.decode("utf-8-sig"))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError("Inventory must contain valid UTF-8 JSON.") from exc

    if not isinstance(data, dict) or set(data) != {"cameras"}:
        raise ValueError('Inventory must be an object with one "cameras" field.')

    entries = data["cameras"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_CAMERAS:
        raise ValueError(f"Inventory must contain 1 to {MAX_CAMERAS} cameras.")

    cameras = []
    names = set()
    urls = set()

    for index, item in enumerate(entries, 1):
        try:
            camera = _validate_camera(item)
            name = camera["name"].casefold()
            url = camera["url"]
            if name in names or url in urls:
                raise ValueError("Duplicate camera name or URL.")

            cameras.append(camera)
            names.add(name)
            urls.add(url)
        except ValueError as exc:
            raise ValueError(f"Camera {index}: {exc}") from exc

    return cameras

