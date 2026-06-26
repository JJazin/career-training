from __future__ import annotations

import os
from pathlib import Path
from wsgiref.simple_server import make_server

from backend_mvp.app import create_app
from backend_mvp.config import AppConfig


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
    with make_server(host, port, app) as server:
        print(f"Serving on http://{host}:{port}")
        server.serve_forever()


if __name__ == "__main__":
    main()
