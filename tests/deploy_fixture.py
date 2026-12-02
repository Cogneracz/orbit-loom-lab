"""Shared HTTP fixture for local release integration tests."""

from http.server import BaseHTTPRequestHandler
import mimetypes
from urllib.parse import unquote


class SiteHandler(BaseHTTPRequestHandler):
    site_root = None
    bad_digest = None
    corrupt_file = None
    wrong_mime = None
    redirect_file = None
    missing_entry_digest = None
    stale_entry_digest = None

    def do_GET(self):
        path = unquote(self.path.split("?", 1)[0])
        if not path.startswith("/exhibit/orbit/"):
            self.send_error(404)
            return
        requested = path.removeprefix("/exhibit/orbit/")
        name = requested or "index.html"
        current_digest = self.site_root.joinpath("current").readlink().parts[1]
        if not requested and current_digest == self.missing_entry_digest:
            self.send_error(404)
            return
        file = self.site_root / "current" / name
        if not file.is_file():
            self.send_error(404)
            return
        self.requests.append((current_digest, requested))
        if not requested:
            self.entry_urls.append(self.path)
        if current_digest == self.bad_digest and name == self.redirect_file:
            self.send_response(302)
            self.send_header("Location", path)
            self.end_headers()
            return
        data = file.read_bytes()
        if current_digest == self.bad_digest and name == self.corrupt_file:
            data += b"changed"
        if not requested and current_digest == self.stale_entry_digest:
            data = b"stale entry"
        mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        if file.suffix == ".js":
            mime = "text/javascript"
        if current_digest == self.bad_digest and name == self.wrong_mime:
            mime = "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        pass
