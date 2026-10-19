"""Mini-Service: сервис коротких ссылок (URL shortener).

Работает только на стандартной библиотеке Python 3.
Эндпоинты:
  GET  /health            -> {"status": "ok", "version": ..., "uptime": ...}
  POST /api/links         -> {"code": "...", "short_url": "...", "url": "..."}
  GET  /api/links         -> список всех ссылок
  GET  /api/links/<code>  -> информация о ссылке (url, переходы)
  DELETE /api/links/<code> -> удаление ссылки
  GET  /api/stats         -> общая статистика (ссылки, переходы)
  GET  /<code>            -> 302 redirect на исходный URL
"""
import json
import os
import secrets
import string
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

VERSION = "0.3.0"
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
CODE_LENGTH = 6
ALPHABET = string.ascii_letters + string.digits
MAX_URL_LENGTH = 2048
STARTED_AT = time.time()


class LinkStorage:
    """Хранилище ссылок в памяти."""

    def __init__(self):
        self._links = {}

    def create(self, url):
        if not is_valid_url(url):
            raise ValueError("invalid url")
        code = self._new_code()
        self._links[code] = {"url": url, "clicks": 0}
        return code

    def get(self, code):
        return self._links.get(code)

    def hit(self, code):
        link = self._links.get(code)
        if link:
            link["clicks"] += 1
        return link

    def delete(self, code):
        return self._links.pop(code, None) is not None

    def stats(self):
        return {
            "links": len(self._links),
            "clicks": sum(v["clicks"] for v in self._links.values()),
        }

    def all(self):
        return [{"code": c, **v} for c, v in self._links.items()]

    def _new_code(self):
        while True:
            code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
            if code not in self._links:
                return code


def is_valid_url(url):
    if not isinstance(url, str) or len(url) > MAX_URL_LENGTH:
        return False
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


storage = LinkStorage()


class Handler(BaseHTTPRequestHandler):
    server_version = "MiniService/" + VERSION

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.rstrip("/") or "/"
        if path == "/health":
            return self._send_json(200, {
                "status": "ok",
                "version": VERSION,
                "uptime": int(time.time() - STARTED_AT),
            })
        if path == "/api/links":
            return self._send_json(200, storage.all())
        if path == "/api/stats":
            return self._send_json(200, storage.stats())
        if path.startswith("/api/links/"):
            link = storage.get(path[len("/api/links/"):])
            if link is None:
                return self._send_json(404, {"error": "not found"})
            return self._send_json(200, link)
        link = storage.hit(path.lstrip("/"))
        if link is None:
            return self._send_json(404, {"error": "not found"})
        self.send_response(302)
        self.send_header("Location", link["url"])
        self.end_headers()

    def do_POST(self):
        if self.path.rstrip("/") != "/api/links":
            return self._send_json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            code = storage.create(data.get("url"))
        except (ValueError, AttributeError):
            return self._send_json(400, {"error": "invalid url"})
        host = self.headers.get("Host", f"localhost:{PORT}")
        return self._send_json(201, {
            "code": code,
            "short_url": f"http://{host}/{code}",
            "url": data["url"],
        })

    def do_DELETE(self):
        path = self.path.rstrip("/")
        if path.startswith("/api/links/") and storage.delete(path[len("/api/links/"):]):
            return self._send_json(200, {"deleted": True})
        return self._send_json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))


def run():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Mini-Service {VERSION} listening on http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run()
