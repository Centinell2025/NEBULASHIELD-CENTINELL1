"""Local Nebula Shield API and static web server. Requires Python 3.10+."""
import argparse
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT = {"assets": [], "incidents": [], "activity": []}
MAX_BYTES = 4_000_000


def valid_snapshot(data):
    if not isinstance(data, dict) or set(data) != set(DEFAULT):
        return False
    if any(not isinstance(rows, list) for rows in data.values()):
        return False
    if len(data["assets"]) > 10000 or len(data["incidents"]) > 5000 or len(data["activity"]) > 200:
        return False
    fields = {
        "assets": {"name": str, "kind": str, "region": str, "public": bool,
                   "encrypted": bool, "logging": bool},
        "incidents": {"title": str, "severity": str, "closed": bool},
        "activity": {"action": str, "date": str},
    }
    for collection, schema in fields.items():
        for row in data[collection]:
            if not isinstance(row, dict) or any(type(row.get(key)) is not kind for key, kind in schema.items()):
                return False
    return all(row["kind"] in {"storage", "database", "compute"} for row in data["assets"]) and all(
        row["severity"] in {"Alta", "Media", "Baja"} for row in data["incidents"]
    )


class Store:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS workspace (id INTEGER PRIMARY KEY, revision INTEGER NOT NULL, payload TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO workspace VALUES (1, 0, ?)", (json.dumps(DEFAULT),))

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def read(self):
        with self.connect() as db:
            revision, payload = db.execute("SELECT revision, payload FROM workspace WHERE id=1").fetchone()
        return {"revision": revision, "snapshot": json.loads(payload)}

    def save(self, revision, snapshot):
        with self.connect() as db:
            updated = db.execute(
                "UPDATE workspace SET revision=revision+1, payload=? WHERE id=1 AND revision=?",
                (json.dumps(snapshot, ensure_ascii=False), revision),
            )
            return updated.rowcount == 1


def handler_for(store):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body, mime):
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def json_reply(self, code, body):
            self.reply(code, json.dumps(body, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def host_allowed(self):
            return self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}",
                                                 f"localhost:{self.server.server_port}"}

        def do_GET(self):
            if not self.host_allowed():
                self.json_reply(403, {"error": "Host not allowed"})
            elif self.path in {"/", "/index.html"}:
                self.reply(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/health":
                self.json_reply(200, {"status": "ok", "revision": store.read()["revision"]})
            elif self.path == "/api/workspace":
                self.json_reply(200, store.read())
            else:
                self.json_reply(404, {"error": "Resource not found"})

        def do_PUT(self):
            host = self.headers.get("Host")
            if not self.host_allowed() or self.headers.get("Origin") not in {None, f"http://{host}"}:
                return self.json_reply(403, {"error": "Origin not allowed"})
            if self.path != "/api/workspace":
                return self.json_reply(404, {"error": "Resource not found"})
            if self.headers.get_content_type() != "application/json":
                return self.json_reply(415, {"error": "JSON required"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= MAX_BYTES:
                    return self.json_reply(413, {"error": "Invalid payload size"})
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict) or type(data.get("revision")) is not int or not 0 <= data["revision"] < 2**63 - 1 or not valid_snapshot(data.get("snapshot")):
                    raise ValueError("Invalid snapshot")
            except (ValueError, RecursionError):
                return self.json_reply(400, {"error": "Invalid payload"})
            if not store.save(data["revision"], data["snapshot"]):
                return self.json_reply(409, {"error": "Workspace revision changed"})
            self.json_reply(200, {"revision": data["revision"] + 1})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--database", type=Path, default=Path("nebula.sqlite3"))
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(Store(args.database))) as server:
        print(f"Nebula Shield: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
