from __future__ import annotations

import io
import os
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from backend.app import create_app
from backend.config import AppConfig


def default_config() -> AppConfig:
    root = Path(os.environ.get("CAREER_TRAINING_DATA_DIR", "./.local/backend-data"))
    return AppConfig(
        data_dir=root,
        db_path=root / "career_training.sqlite3",
        agent_cli=os.environ.get("CAREER_TRAINING_AGENT_CLI", "python3"),
        default_provider=os.environ.get("CAREER_TRAINING_PROVIDER", "fake"),
    )


def main() -> None:
    config = default_config()
    app = create_app(config)
    host = os.environ.get("CAREER_TRAINING_HOST", "127.0.0.1")
    port = int(os.environ.get("CAREER_TRAINING_PORT", "8765"))

    class Handler(BaseHTTPRequestHandler):
        def do_OPTIONS(self):
            self._handle()

        def do_GET(self):
            self._handle()

        def do_POST(self):
            self._handle()

        def do_PATCH(self):
            self._handle()

        def _handle(self):
            length = int(self.headers.get("Content-Length") or "0")
            body = self.rfile.read(length) if length else b""
            status_headers = {}

            def start_response(status, headers):
                status_headers["status"] = status
                status_headers["headers"] = headers

            environ = {
                "REQUEST_METHOD": self.command,
                "PATH_INFO": self.path.split("?", 1)[0],
                "QUERY_STRING": self.path.split("?", 1)[1] if "?" in self.path else "",
                "SERVER_NAME": host,
                "SERVER_PORT": str(port),
                "SERVER_PROTOCOL": self.protocol_version,
                "wsgi.version": (1, 0),
                "wsgi.url_scheme": "http",
                "wsgi.input": io.BytesIO(body),
                "wsgi.errors": sys.stderr,
                "wsgi.multithread": False,
                "wsgi.multiprocess": False,
                "wsgi.run_once": False,
                "CONTENT_LENGTH": str(len(body)),
                "CONTENT_TYPE": self.headers.get("Content-Type", ""),
            }
            for name, value in self.headers.items():
                key = "HTTP_" + name.upper().replace("-", "_")
                if key not in {"HTTP_CONTENT_TYPE", "HTTP_CONTENT_LENGTH"}:
                    environ[key] = value

            chunks = list(app(environ, start_response))
            response_body = b"".join(chunks)
            code = int(status_headers["status"].split()[0])
            self.send_response(code)
            headers = [(k, v) for k, v in status_headers["headers"] if k.lower() != "content-length"]
            for key, value in headers:
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(response_body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(response_body)

    with ThreadingHTTPServer((host, port), Handler) as server:
        print(f"Serving on http://{host}:{port}")
        server.serve_forever()


if __name__ == "__main__":
    main()
