"""Compare a selected immutable release with bytes served at its public subpath."""

import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request

from deploy.archive import sha256_file


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        return None


def _read(url, maximum):
    request = Request(url, headers={"Cache-Control": "no-cache", "Pragma": "no-cache"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=8) as response:
            data = response.read(maximum + 1)
            if len(data) > maximum:
                raise ValueError("HTTP response exceeds expected size")
            return data, response.headers.get_content_type()
    except HTTPError as error:
        error.close()
        raise ValueError("HTTP status refused") from None


def verify_http(settings, context, site, inventory):
    site = Path(site)
    expected = context.identity
    if json.loads((site / "release.json").read_text()) != expected:
        raise ValueError("local release identity mismatch")
    for name, digest in inventory.items():
        if sha256_file(site / name) != digest:
            raise ValueError("retained file changed")
    base = settings.public_url.rstrip("/") + "/"
    token = "?verify=" + context.digest

    def get(name, limit):
        return _read(base + quote(name, safe="/") + token, limit)

    identity_bytes, identity_type = get("release.json", 4096)
    if identity_type != "application/json" or json.loads(identity_bytes) != expected:
        raise ValueError("served release identity mismatch")
    html = (site / "index.html").read_bytes()
    served_html, html_type = get("index.html", len(html))
    if served_html != html or html_type != "text/html":
        raise ValueError("served entry differs")
    entry_html, entry_type = _read(settings.public_url, len(html))
    if entry_html != html or entry_type != "text/html":
        raise ValueError("served entry differs")
    referenced = set(re.findall(rb'<script\b[^>]*\bsrc="([^"]+)"', html))
    if not referenced:
        raise ValueError("entry has no script bundle")
    for raw in referenced:
        name = raw.decode("utf-8")
        normalized = name.removeprefix("./")
        if name.startswith(("/", "http:", "https:")) or "?" in name or "#" in name or normalized not in inventory or not normalized.endswith(".js"):
            raise ValueError("entry references unsafe script")
    for name in sorted(inventory):
        local = (site / name).read_bytes()
        served, mime = get(name, len(local))
        expected_mime = ("application/wasm" if name.endswith(".wasm") else
                         "text/javascript" if name.endswith(".js") else
                         "text/css" if name.endswith(".css") else
                         "text/html" if name.endswith(".html") else
                         "application/json" if name.endswith(".json") else None)
        if served != local or (expected_mime is not None and mime != expected_mime):
            raise ValueError("served asset differs")
    final_identity, final_type = get("release.json", 4096)
    if final_type != "application/json" or final_identity != identity_bytes:
        raise ValueError("served release changed during verification")
    return {**expected, "healthy": True}
