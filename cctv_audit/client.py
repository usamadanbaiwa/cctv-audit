"""Check whether a camera's management page responds to HTTP HEAD."""

import math
import ssl
from urllib.error import HTTPError, URLError
from urllib.request import (
    HTTPRedirectHandler,
    HTTPSHandler,
    ProxyHandler,
    Request,
    build_opener,
)

from . import __version__
from .inventory import validate_url


def positive_timeout(value):
    try:
        timeout = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Timeout must be a finite number greater than zero.") from exc

    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Timeout must be a finite number greater than zero.")

    return timeout


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A redirect could point outside the camera list the user approved.
        return None


def _status(camera, code):
    if 300 <= code < 400:
        status = "redirect-not-followed"
    elif code in (401, 403):
        status = "access-restricted"
    elif 200 <= code < 300:
        status = "responding"
    else:
        status = "http-error"

    return {
        "name": camera["name"],
        "url": camera["url"],
        "status": status,
        "http_status": code,
    }


def check_camera(camera, timeout=5):
    url = validate_url(camera["url"])
    timeout = positive_timeout(timeout)

    # Connect directly so environment proxies do not receive local camera URLs.
    opener = build_opener(
        ProxyHandler({}),
        NoRedirect(),
        HTTPSHandler(context=ssl.create_default_context()),
    )
    request = Request(
        url,
        method="HEAD",
        headers={"User-Agent": f"cctv-audit/{__version__}"},
    )

    try:
        with opener.open(request, timeout=timeout) as response:
            return _status(camera, response.status)
    except HTTPError as exc:
        code = exc.code
        exc.close()
        return _status(camera, code)
    except (URLError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, ssl.SSLCertVerificationError):
            message = "TLS certificate verification failed."
        else:
            message = "Connection failed or timed out."

        # Keep raw server messages out of reports; they can contain private data.
        return {
            "name": camera["name"],
            "url": camera["url"],
            "status": "unreachable",
            "error": message,
        }

