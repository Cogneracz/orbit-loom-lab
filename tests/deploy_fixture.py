"""Shared HTTP fixture for local release integration tests."""

from http.server import BaseHTTPRequestHandler
import mimetypes
import os
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

from deploy import release
from deploy.context import load_context, load_settings
from deploy.release import run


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


def assert_retained_fifo_refused(self, action, environ, path, current):
    context = load_context(environ)
    records = {record.name: record.read_bytes() for record in (self.root / ".verified").iterdir()}
    original_mode = path.parent.stat().st_mode & 0o777
    saved = path.with_name(path.name + ".saved")
    path.parent.chmod(0o700)
    path.rename(saved)
    os.mkfifo(path)
    read_text = Path.read_text
    hash_file = release.sha256_file

    def guarded_read(file, *args, **kwargs):
        if file == path:
            raise AssertionError("attempted to read a FIFO")
        return read_text(file, *args, **kwargs)

    def guarded_hash(file):
        if file == path:
            raise AssertionError("attempted to hash a FIFO")
        return hash_file(file)

    try:
        with patch.object(Path, "read_text", guarded_read), patch("deploy.release.sha256_file", guarded_hash):
            with self.assertRaisesRegex(ValueError, "non-regular file"):
                run(action, context, load_settings(context, environ))
        self.assertEqual((self.root / "current").readlink().parts[1], current)
        self.assertEqual({record.name: record.read_bytes() for record in (self.root / ".verified").iterdir()}, records)
    finally:
        path.unlink()
        saved.rename(path)
        path.parent.chmod(original_mode)
