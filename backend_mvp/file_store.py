from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path


class FileStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write_json(self, category: str, payload: object) -> str:
        path = self.root / category / f"{uuid.uuid4().hex}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(path)

    def write_text(self, category: str, content: str, suffix: str = ".txt") -> str:
        path = self.root / category / f"{uuid.uuid4().hex}{suffix}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return str(path)

    def copy_in(self, source_path: str, category: str) -> str:
        source = Path(source_path)
        target = self.root / category / f"{uuid.uuid4().hex}{source.suffix or '.md'}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        return str(target)

