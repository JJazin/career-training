from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


SCHEMA = """
CREATE TABLE IF NOT EXISTS courses (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  source_type TEXT NOT NULL DEFAULT 'manual',
  source_url TEXT,
  source_path TEXT,
  status TEXT NOT NULL DEFAULT 'draft',
  note TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS modules (
  id TEXT PRIMARY KEY,
  course_id TEXT NOT NULL REFERENCES courses(id),
  title TEXT NOT NULL,
  order_no INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'not_started',
  note TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS knowledge_points (
  id TEXT PRIMARY KEY,
  module_id TEXT NOT NULL REFERENCES modules(id),
  title TEXT NOT NULL,
  mastery_level INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'not_started',
  note TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
  id TEXT PRIMARY KEY,
  course_id TEXT NOT NULL REFERENCES courses(id),
  module_id TEXT NOT NULL REFERENCES modules(id),
  status TEXT NOT NULL DEFAULT 'draft',
  question_type TEXT NOT NULL,
  difficulty TEXT NOT NULL,
  current_version_no INTEGER NOT NULL DEFAULT 1,
  published_version_no INTEGER,
  created_by TEXT NOT NULL DEFAULT 'system',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS question_versions (
  id TEXT PRIMARY KEY,
  question_id TEXT NOT NULL REFERENCES questions(id),
  version_no INTEGER NOT NULL,
  stem TEXT NOT NULL,
  reference_answer TEXT NOT NULL,
  scoring_rubric TEXT NOT NULL,
  source_type TEXT NOT NULL,
  raw_generation_text TEXT,
  raw_generation_path TEXT,
  scoring_rubric_json TEXT,
  prompt_path TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS question_knowledge_points (
  id TEXT PRIMARY KEY,
  question_id TEXT NOT NULL REFERENCES questions(id),
  knowledge_point_id TEXT NOT NULL REFERENCES knowledge_points(id),
  is_primary INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS attempts (
  id TEXT PRIMARY KEY,
  question_id TEXT NOT NULL REFERENCES questions(id),
  question_version_no INTEGER NOT NULL,
  answer_text TEXT NOT NULL,
  answer_format TEXT NOT NULL DEFAULT 'markdown',
  score INTEGER,
  submit_status TEXT NOT NULL DEFAULT 'submitted',
  submit_at TEXT NOT NULL,
  version_no INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ai_reviews (
  id TEXT PRIMARY KEY,
  attempt_id TEXT NOT NULL REFERENCES attempts(id),
  provider TEXT NOT NULL,
  prompt_text TEXT,
  prompt_path TEXT,
  raw_output_text TEXT,
  raw_output_path TEXT,
  parsed_output_json TEXT,
  score INTEGER,
  mistake_reason TEXT,
  suggestion TEXT,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS review_tasks (
  id TEXT PRIMARY KEY,
  question_id TEXT NOT NULL REFERENCES questions(id),
  attempt_id TEXT NOT NULL REFERENCES attempts(id),
  course_id TEXT NOT NULL REFERENCES courses(id),
  knowledge_point_id TEXT REFERENCES knowledge_points(id),
  due_date TEXT NOT NULL,
  priority TEXT NOT NULL,
  reason TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  generated_at TEXT NOT NULL,
  completed_at TEXT,
  skip_reason TEXT,
  next_review_at TEXT
);
CREATE TABLE IF NOT EXISTS training_records (
  id TEXT PRIMARY KEY,
  course_id TEXT NOT NULL REFERENCES courses(id),
  module_id TEXT NOT NULL REFERENCES modules(id),
  knowledge_point_ids TEXT NOT NULL,
  question_id TEXT NOT NULL REFERENCES questions(id),
  attempt_id TEXT NOT NULL REFERENCES attempts(id),
  ai_review_id TEXT REFERENCES ai_reviews(id),
  summary TEXT,
  evidence_flag INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence_items (
  id TEXT PRIMARY KEY,
  training_record_id TEXT NOT NULL REFERENCES training_records(id),
  title TEXT NOT NULL,
  content TEXT NOT NULL,
  can_be_resume_line INTEGER NOT NULL DEFAULT 0,
  export_markdown TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY,
  course_id TEXT REFERENCES courses(id),
  job_type TEXT NOT NULL,
  status TEXT NOT NULL,
  error_message TEXT,
  context_json TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_invocations (
  id TEXT PRIMARY KEY,
  job_id TEXT NOT NULL REFERENCES jobs(id),
  provider TEXT NOT NULL,
  cli_name TEXT NOT NULL,
  command_line TEXT NOT NULL,
  request_payload_path TEXT,
  response_payload_path TEXT,
  exit_code INTEGER,
  status TEXT NOT NULL,
  error_message TEXT,
  started_at TEXT NOT NULL,
  finished_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS app_settings (
  id TEXT PRIMARY KEY,
  key TEXT NOT NULL UNIQUE,
  value TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
"""


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def is_ready(self) -> bool:
        with self.connect() as conn:
            conn.execute("SELECT 1")
        return True

    def create_course(self, payload: dict) -> dict:
        course_id = new_id("course")
        now = utc_now()
        row = {
            "id": course_id,
            "name": payload["name"],
            "source_type": payload.get("source_type", "manual"),
            "source_url": payload.get("source_url"),
            "source_path": payload.get("source_path"),
            "status": payload.get("status", "draft"),
            "note": payload.get("note"),
            "created_at": now,
            "updated_at": now,
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO courses (id, name, source_type, source_url, source_path, status, note, created_at, updated_at)
                VALUES (:id, :name, :source_type, :source_url, :source_path, :status, :note, :created_at, :updated_at)
                """,
                row,
            )
        return row

    def update_course(self, course_id: str, payload: dict) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
            if row is None:
                return None
            updated = dict(row)
            updated.update({key: payload[key] for key in ("name", "source_type", "source_url", "source_path", "note", "status") if key in payload})
            updated["updated_at"] = utc_now()
            conn.execute(
                """
                UPDATE courses
                SET name = :name, source_type = :source_type, source_url = :source_url,
                    source_path = :source_path, note = :note, status = :status, updated_at = :updated_at
                WHERE id = :id
                """,
                updated,
            )
        return self.get_course(course_id)

    def list_courses(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT c.*, COUNT(DISTINCT m.id) AS module_count, COUNT(DISTINCT kp.id) AS knowledge_point_count,
                       COALESCE(AVG(kp.mastery_level), 0) AS progress
                FROM courses c
                LEFT JOIN modules m ON m.course_id = c.id
                LEFT JOIN knowledge_points kp ON kp.module_id = m.id
                GROUP BY c.id
                ORDER BY c.created_at ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def archive_course(self, course_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
            if row is None:
                return None
            conn.execute(
                "UPDATE courses SET status = 'archived', updated_at = ? WHERE id = ?",
                (utc_now(), course_id),
            )
        return self.get_course(course_id)

    def get_course(self, course_id: str) -> dict | None:
        with self.connect() as conn:
            course = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
            if course is None:
                return None
            modules = [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM modules WHERE course_id = ? ORDER BY order_no, created_at",
                    (course_id,),
                ).fetchall()
            ]
            module_ids = [row["id"] for row in modules]
            knowledge_points = []
            if module_ids:
                placeholders = ",".join("?" for _ in module_ids)
                knowledge_points = [
                    dict(row)
                    for row in conn.execute(
                        f"SELECT * FROM knowledge_points WHERE module_id IN ({placeholders}) ORDER BY created_at",
                        module_ids,
                    ).fetchall()
                ]
        return {
            **dict(course),
            "modules": modules,
            "knowledge_points": knowledge_points,
        }

    def create_module(self, course_id: str, payload: dict) -> dict:
        module_id = new_id("module")
        now = utc_now()
        with self.connect() as conn:
            if conn.execute("SELECT 1 FROM courses WHERE id = ?", (course_id,)).fetchone() is None:
                raise sqlite3.IntegrityError(f"course not found: {course_id}")
            max_order = conn.execute(
                "SELECT COALESCE(MAX(order_no), 0) FROM modules WHERE course_id = ?",
                (course_id,),
            ).fetchone()[0]
            row = {
                "id": module_id,
                "course_id": course_id,
                "title": payload["title"],
                "order_no": payload.get("order_no", max_order + 1),
                "status": payload.get("status", "not_started"),
                "note": payload.get("note"),
                "created_at": now,
                "updated_at": now,
            }
            conn.execute(
                """
                INSERT INTO modules (id, course_id, title, order_no, status, note, created_at, updated_at)
                VALUES (:id, :course_id, :title, :order_no, :status, :note, :created_at, :updated_at)
                """,
                row,
            )
        return row

    def update_module(self, module_id: str, payload: dict) -> dict | None:
        with self.connect() as conn:
            existing = conn.execute("SELECT * FROM modules WHERE id = ?", (module_id,)).fetchone()
            if existing is None:
                return None
            row = dict(existing)
            row.update({key: payload[key] for key in ("title", "status", "note", "order_no") if key in payload})
            row["updated_at"] = utc_now()
            conn.execute(
                """
                UPDATE modules SET title = :title, order_no = :order_no, status = :status, note = :note, updated_at = :updated_at
                WHERE id = :id
                """,
                row,
            )
        return row

    def create_knowledge_point(self, module_id: str, payload: dict) -> dict:
        point_id = new_id("kp")
        now = utc_now()
        row = {
            "id": point_id,
            "module_id": module_id,
            "title": payload["title"],
            "mastery_level": payload.get("mastery_level", 0),
            "status": payload.get("status", "not_started"),
            "note": payload.get("note"),
            "created_at": now,
            "updated_at": now,
        }
        with self.connect() as conn:
            if conn.execute("SELECT 1 FROM modules WHERE id = ?", (module_id,)).fetchone() is None:
                raise sqlite3.IntegrityError(f"module not found: {module_id}")
            conn.execute(
                """
                INSERT INTO knowledge_points (id, module_id, title, mastery_level, status, note, created_at, updated_at)
                VALUES (:id, :module_id, :title, :mastery_level, :status, :note, :created_at, :updated_at)
                """,
                row,
            )
        return row

    def update_knowledge_point(self, point_id: str, payload: dict) -> dict | None:
        with self.connect() as conn:
            existing = conn.execute("SELECT * FROM knowledge_points WHERE id = ?", (point_id,)).fetchone()
            if existing is None:
                return None
            row = dict(existing)
            row.update(
                {
                    key: payload[key]
                    for key in ("title", "mastery_level", "status", "note")
                    if key in payload
                }
            )
            row["updated_at"] = utc_now()
            conn.execute(
                """
                UPDATE knowledge_points
                SET title = :title, mastery_level = :mastery_level, status = :status, note = :note, updated_at = :updated_at
                WHERE id = :id
                """,
                row,
            )
        return row

    def import_markdown(self, course_id: str, markdown_text: str, source_reference: str) -> dict:
        job_id = new_id("job")
        now = utc_now()
        try:
            with self.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO jobs (id, course_id, job_type, status, error_message, context_json, created_at, updated_at)
                    VALUES (?, ?, 'import_markdown', 'running', NULL, ?, ?, ?)
                    """,
                    (job_id, course_id, source_reference, now, now),
                )
                modules = []
                current_module_id = None
                order_no = conn.execute(
                    "SELECT COALESCE(MAX(order_no), 0) FROM modules WHERE course_id = ?",
                    (course_id,),
                ).fetchone()[0]
                for line in markdown_text.splitlines():
                    stripped = line.strip()
                    if not stripped:
                        continue
                    if stripped.startswith("#"):
                        title = stripped.lstrip("#").strip()
                        order_no += 1
                        module = {
                            "id": new_id("module"),
                            "course_id": course_id,
                            "title": title,
                            "order_no": order_no,
                            "status": "not_started",
                            "note": f"imported from {source_reference}",
                            "created_at": now,
                            "updated_at": now,
                        }
                        conn.execute(
                            """
                            INSERT INTO modules (id, course_id, title, order_no, status, note, created_at, updated_at)
                            VALUES (:id, :course_id, :title, :order_no, :status, :note, :created_at, :updated_at)
                            """,
                            module,
                        )
                        modules.append(module)
                        current_module_id = module["id"]
                    elif stripped.startswith("-") and current_module_id:
                        point = {
                            "id": new_id("kp"),
                            "module_id": current_module_id,
                            "title": stripped.lstrip("-").strip(),
                            "mastery_level": 0,
                            "status": "not_started",
                            "note": f"imported from {source_reference}",
                            "created_at": now,
                            "updated_at": now,
                        }
                        conn.execute(
                            """
                            INSERT INTO knowledge_points (id, module_id, title, mastery_level, status, note, created_at, updated_at)
                            VALUES (:id, :module_id, :title, :mastery_level, :status, :note, :created_at, :updated_at)
                            """,
                            point,
                        )
                conn.execute(
                    "UPDATE jobs SET status = 'success', updated_at = ? WHERE id = ?",
                    (utc_now(), job_id),
                )
            return {"job_id": job_id, "source_path": source_reference}
        except Exception as exc:
            with self.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO jobs (id, course_id, job_type, status, error_message, context_json, created_at, updated_at)
                    VALUES (?, ?, 'import_markdown', 'failed', ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET status = excluded.status, error_message = excluded.error_message, updated_at = excluded.updated_at
                    """,
                    (job_id, course_id, str(exc), source_reference, now, utc_now()),
                )
            raise

    def create_job(self, course_id: str | None, job_type: str, context_json: str) -> str:
        job_id = new_id("job")
        now = utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (id, course_id, job_type, status, error_message, context_json, created_at, updated_at)
                VALUES (?, ?, ?, 'running', NULL, ?, ?, ?)
                """,
                (job_id, course_id, job_type, context_json, now, now),
            )
        return job_id

    def finish_job(self, job_id: str, status: str, error_message: str | None = None) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE jobs SET status = ?, error_message = ?, updated_at = ? WHERE id = ?",
                (status, error_message, utc_now(), job_id),
            )

    def log_agent_invocation(self, job_id: str, provider: str, cli_name: str, result) -> str:
        row = {
            "id": new_id("invoke"),
            "job_id": job_id,
            "provider": provider,
            "cli_name": cli_name,
            "command_line": result.command_line,
            "request_payload_path": result.request_payload_path,
            "response_payload_path": result.response_payload_path,
            "exit_code": result.exit_code,
            "status": result.status,
            "error_message": result.error_message,
            "started_at": result.started_at,
            "finished_at": result.finished_at,
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO agent_invocations
                (id, job_id, provider, cli_name, command_line, request_payload_path, response_payload_path, exit_code, status, error_message, started_at, finished_at)
                VALUES (:id, :job_id, :provider, :cli_name, :command_line, :request_payload_path, :response_payload_path, :exit_code, :status, :error_message, :started_at, :finished_at)
                """,
                row,
            )
        return row["id"]

    def get_module(self, module_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM modules WHERE id = ?", (module_id,)).fetchone()
        return dict(row) if row else None

    def list_knowledge_points(self, module_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM knowledge_points WHERE module_id = ? ORDER BY created_at",
                (module_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_knowledge_point(self, point_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM knowledge_points WHERE id = ?", (point_id,)).fetchone()
        return dict(row) if row else None

    def create_question(self, payload: dict, version_payload: dict, knowledge_point_ids: list[str]) -> dict:
        now = utc_now()
        question = {
            "id": new_id("question"),
            "course_id": payload["course_id"],
            "module_id": payload["module_id"],
            "status": payload.get("status", "draft"),
            "question_type": payload["question_type"],
            "difficulty": payload["difficulty"],
            "current_version_no": 1,
            "published_version_no": None,
            "created_by": payload.get("created_by", "system"),
            "created_at": now,
            "updated_at": now,
        }
        version = {
            "id": new_id("qv"),
            "question_id": question["id"],
            "version_no": 1,
            "stem": version_payload["stem"],
            "reference_answer": version_payload["reference_answer"],
            "scoring_rubric": version_payload["scoring_rubric"],
            "source_type": version_payload.get("source_type", "generated"),
            "raw_generation_text": version_payload.get("raw_generation_text"),
            "raw_generation_path": version_payload.get("raw_generation_path"),
            "scoring_rubric_json": version_payload.get("scoring_rubric_json"),
            "prompt_path": version_payload.get("prompt_path"),
            "created_at": now,
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO questions
                (id, course_id, module_id, status, question_type, difficulty, current_version_no, published_version_no, created_by, created_at, updated_at)
                VALUES (:id, :course_id, :module_id, :status, :question_type, :difficulty, :current_version_no, :published_version_no, :created_by, :created_at, :updated_at)
                """,
                question,
            )
            conn.execute(
                """
                INSERT INTO question_versions
                (id, question_id, version_no, stem, reference_answer, scoring_rubric, source_type, raw_generation_text, raw_generation_path, scoring_rubric_json, prompt_path, created_at)
                VALUES (:id, :question_id, :version_no, :stem, :reference_answer, :scoring_rubric, :source_type, :raw_generation_text, :raw_generation_path, :scoring_rubric_json, :prompt_path, :created_at)
                """,
                version,
            )
            for index, knowledge_point_id in enumerate(knowledge_point_ids):
                conn.execute(
                    """
                    INSERT INTO question_knowledge_points (id, question_id, knowledge_point_id, is_primary)
                    VALUES (?, ?, ?, ?)
                    """,
                    (new_id("qkp"), question["id"], knowledge_point_id, 1 if index == 0 else 0),
                )
        return self.get_question(question["id"])

    def get_question(self, question_id: str) -> dict | None:
        with self.connect() as conn:
            question = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
            if question is None:
                return None
            version = conn.execute(
                """
                SELECT * FROM question_versions
                WHERE question_id = ? AND version_no = ?
                """,
                (question_id, question["current_version_no"]),
            ).fetchone()
            knowledge_point_ids = [
                row["knowledge_point_id"]
                for row in conn.execute(
                    "SELECT knowledge_point_id FROM question_knowledge_points WHERE question_id = ? ORDER BY is_primary DESC, id",
                    (question_id,),
                ).fetchall()
            ]
        version_payload = dict(version)
        version_payload["question_version_id"] = version_payload.pop("id")
        version_payload["raw_output_text"] = version_payload.pop("raw_generation_text")
        version_payload["raw_output_path"] = version_payload.pop("raw_generation_path")
        return {**dict(question), **version_payload, "knowledge_point_ids": knowledge_point_ids}

    def update_question(self, question_id: str, payload: dict) -> dict | None:
        question = self.get_question(question_id)
        if question is None:
            return None
        next_version_no = question["current_version_no"] + 1
        now = utc_now()
        version = {
            "id": new_id("qv"),
            "question_id": question_id,
            "version_no": next_version_no,
            "stem": payload.get("stem", question["stem"]),
            "reference_answer": payload.get("reference_answer", question["reference_answer"]),
            "scoring_rubric": payload.get("scoring_rubric", question["scoring_rubric"]),
            "source_type": "edited",
            "raw_generation_text": question.get("raw_generation_text"),
            "raw_generation_path": question.get("raw_generation_path"),
            "scoring_rubric_json": question.get("scoring_rubric_json"),
            "prompt_path": question.get("prompt_path"),
            "created_at": now,
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO question_versions
                (id, question_id, version_no, stem, reference_answer, scoring_rubric, source_type, raw_generation_text, raw_generation_path, scoring_rubric_json, prompt_path, created_at)
                VALUES (:id, :question_id, :version_no, :stem, :reference_answer, :scoring_rubric, :source_type, :raw_generation_text, :raw_generation_path, :scoring_rubric_json, :prompt_path, :created_at)
                """,
                version,
            )
            conn.execute(
                "UPDATE questions SET current_version_no = ?, updated_at = ? WHERE id = ?",
                (next_version_no, now, question_id),
            )
        return self.get_question(question_id)

    def publish_question(self, question_id: str) -> dict | None:
        question = self.get_question(question_id)
        if question is None:
            return None
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE questions
                SET status = 'published', published_version_no = ?, updated_at = ?
                WHERE id = ?
                """,
                (question["current_version_no"], utc_now(), question_id),
            )
        return self.get_question(question_id)

    def create_attempt(self, question_id: str, payload: dict) -> dict:
        question = self.get_question(question_id)
        if question is None:
            raise sqlite3.IntegrityError(f"question not found: {question_id}")
        now = utc_now()
        row = {
            "id": new_id("attempt"),
            "question_id": question_id,
            "question_version_no": question["published_version_no"],
            "answer_text": payload["answer_text"],
            "answer_format": payload.get("answer_format", "markdown"),
            "score": None,
            "submit_status": "submitted",
            "submit_at": now,
            "version_no": 1,
            "created_at": now,
            "updated_at": now,
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO attempts
                (id, question_id, question_version_no, answer_text, answer_format, score, submit_status, submit_at, version_no, created_at, updated_at)
                VALUES (:id, :question_id, :question_version_no, :answer_text, :answer_format, :score, :submit_status, :submit_at, :version_no, :created_at, :updated_at)
                """,
                row,
            )
        return row

    def get_attempt(self, attempt_id: str) -> dict | None:
        with self.connect() as conn:
            attempt = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
            if attempt is None:
                return None
            review = conn.execute(
                "SELECT * FROM ai_reviews WHERE attempt_id = ? ORDER BY created_at DESC LIMIT 1",
                (attempt_id,),
            ).fetchone()
        payload = dict(attempt)
        if review:
            payload["review"] = dict(review)
        return payload

    def create_ai_review(self, attempt_id: str, provider: str, result, parsed_output: dict | None) -> dict:
        row = {
            "id": new_id("review"),
            "attempt_id": attempt_id,
            "provider": provider,
            "prompt_text": None,
            "prompt_path": result.request_payload_path,
            "raw_output_text": result.raw_output_text,
            "raw_output_path": result.response_payload_path,
            "parsed_output_json": json.dumps(parsed_output, ensure_ascii=False) if parsed_output else None,
            "score": parsed_output.get("score") if parsed_output else None,
            "mistake_reason": parsed_output.get("mistake_reason") if parsed_output else None,
            "suggestion": parsed_output.get("suggestion") if parsed_output else None,
            "status": "success" if result.status == "success" else "failed",
            "created_at": utc_now(),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO ai_reviews
                (id, attempt_id, provider, prompt_text, prompt_path, raw_output_text, raw_output_path, parsed_output_json, score, mistake_reason, suggestion, status, created_at)
                VALUES (:id, :attempt_id, :provider, :prompt_text, :prompt_path, :raw_output_text, :raw_output_path, :parsed_output_json, :score, :mistake_reason, :suggestion, :status, :created_at)
                """,
                row,
            )
            if parsed_output and parsed_output.get("score") is not None:
                conn.execute(
                    "UPDATE attempts SET score = ?, submit_status = 'reviewed', updated_at = ? WHERE id = ?",
                    (parsed_output["score"], utc_now(), attempt_id),
                )
        return row

    def create_training_record(self, attempt_id: str, ai_review_id: str, summary: str) -> dict:
        with self.connect() as conn:
            attempt = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
            question = conn.execute("SELECT * FROM questions WHERE id = ?", (attempt["question_id"],)).fetchone()
            knowledge_point_ids = [
                row["knowledge_point_id"]
                for row in conn.execute(
                    "SELECT knowledge_point_id FROM question_knowledge_points WHERE question_id = ? ORDER BY is_primary DESC, id",
                    (question["id"],),
                ).fetchall()
            ]
            row = {
                "id": new_id("record"),
                "course_id": question["course_id"],
                "module_id": question["module_id"],
                "knowledge_point_ids": ",".join(knowledge_point_ids),
                "question_id": question["id"],
                "attempt_id": attempt_id,
                "ai_review_id": ai_review_id,
                "summary": summary,
                "evidence_flag": 0,
                "created_at": utc_now(),
            }
            conn.execute(
                """
                INSERT INTO training_records
                (id, course_id, module_id, knowledge_point_ids, question_id, attempt_id, ai_review_id, summary, evidence_flag, created_at)
                VALUES (:id, :course_id, :module_id, :knowledge_point_ids, :question_id, :attempt_id, :ai_review_id, :summary, :evidence_flag, :created_at)
                """,
                row,
            )
        return row

    def create_review_task(self, attempt_id: str, reason: str, priority: str, score: int | None) -> dict:
        with self.connect() as conn:
            attempt = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
            question = conn.execute("SELECT * FROM questions WHERE id = ?", (attempt["question_id"],)).fetchone()
            point = conn.execute(
                "SELECT knowledge_point_id FROM question_knowledge_points WHERE question_id = ? ORDER BY is_primary DESC, id LIMIT 1",
                (question["id"],),
            ).fetchone()
            row = {
                "id": new_id("reviewtask"),
                "question_id": question["id"],
                "attempt_id": attempt_id,
                "course_id": question["course_id"],
                "knowledge_point_id": point["knowledge_point_id"] if point else None,
                "due_date": date.today().isoformat(),
                "priority": priority,
                "reason": reason,
                "status": "pending",
                "generated_at": utc_now(),
                "completed_at": None,
                "skip_reason": None,
                "next_review_at": (date.today() + timedelta(days=1 if (score or 0) < 80 else 3)).isoformat(),
            }
            conn.execute(
                """
                INSERT INTO review_tasks
                (id, question_id, attempt_id, course_id, knowledge_point_id, due_date, priority, reason, status, generated_at, completed_at, skip_reason, next_review_at)
                VALUES (:id, :question_id, :attempt_id, :course_id, :knowledge_point_id, :due_date, :priority, :reason, :status, :generated_at, :completed_at, :skip_reason, :next_review_at)
                """,
                row,
            )
        return row

    def list_review_today(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT rt.*, q.question_type, a.score AS last_score, qv.stem
                FROM review_tasks rt
                JOIN questions q ON q.id = rt.question_id
                JOIN attempts a ON a.id = rt.attempt_id
                JOIN question_versions qv ON qv.question_id = q.id AND qv.version_no = a.question_version_no
                WHERE rt.status = 'pending'
                ORDER BY CASE rt.priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, rt.generated_at DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def complete_review(self, task_id: str, score: int | None, note: str | None) -> dict | None:
        with self.connect() as conn:
            task = conn.execute("SELECT * FROM review_tasks WHERE id = ?", (task_id,)).fetchone()
            if task is None:
                return None
            completed_at = utc_now()
            next_review_at = (date.today() + timedelta(days=7 if (score or 0) >= 85 else 3)).isoformat()
            conn.execute(
                """
                UPDATE review_tasks
                SET status = 'completed', completed_at = ?, skip_reason = ?, next_review_at = ?
                WHERE id = ?
                """,
                (completed_at, note, next_review_at, task_id),
            )
            if task["knowledge_point_id"] and score is not None:
                conn.execute(
                    """
                    UPDATE knowledge_points
                    SET mastery_level = CASE WHEN mastery_level < ? THEN ? ELSE mastery_level END,
                        status = CASE WHEN ? >= 85 THEN 'mastered' ELSE 'learning' END,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (score, score, score, utc_now(), task["knowledge_point_id"]),
                )
            row = conn.execute("SELECT * FROM review_tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)

    def skip_review(self, task_id: str, reason: str | None) -> dict | None:
        with self.connect() as conn:
            task = conn.execute("SELECT * FROM review_tasks WHERE id = ?", (task_id,)).fetchone()
            if task is None:
                return None
            conn.execute(
                """
                UPDATE review_tasks
                SET status = 'skipped', completed_at = ?, skip_reason = ?
                WHERE id = ?
                """,
                (utc_now(), reason, task_id),
            )
            row = conn.execute("SELECT * FROM review_tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)

    def list_records(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT tr.*, qv.stem, ar.score, ar.suggestion
                FROM training_records tr
                LEFT JOIN ai_reviews ar ON ar.id = tr.ai_review_id
                LEFT JOIN attempts a ON a.id = tr.attempt_id
                LEFT JOIN questions q ON q.id = tr.question_id
                LEFT JOIN question_versions qv ON qv.question_id = q.id AND qv.version_no = a.question_version_no
                ORDER BY tr.created_at DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def create_evidence(self, payload: dict) -> dict:
        with self.connect() as conn:
            if conn.execute(
                "SELECT 1 FROM training_records WHERE id = ?",
                (payload["training_record_id"],),
            ).fetchone() is None:
                raise sqlite3.IntegrityError(f"training record not found: {payload['training_record_id']}")
        row = {
            "id": new_id("evidence"),
            "training_record_id": payload["training_record_id"],
            "title": payload["title"],
            "content": payload["content"],
            "can_be_resume_line": 1 if payload.get("can_be_resume_line") else 0,
            "export_markdown": f"# {payload['title']}\n\n{payload['content']}\n",
            "created_at": utc_now(),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO evidence_items
                (id, training_record_id, title, content, can_be_resume_line, export_markdown, created_at)
                VALUES (:id, :training_record_id, :title, :content, :can_be_resume_line, :export_markdown, :created_at)
                """,
                row,
            )
            conn.execute(
                "UPDATE training_records SET evidence_flag = 1 WHERE id = ?",
                (payload["training_record_id"],),
            )
        return row

    def dashboard(self) -> dict:
        with self.connect() as conn:
            today_training = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT q.id, qv.stem AS title, c.name || ' / ' || m.title AS subtitle
                    FROM questions q
                    JOIN question_versions qv ON qv.question_id = q.id AND qv.version_no = q.published_version_no
                    JOIN courses c ON c.id = q.course_id
                    JOIN modules m ON m.id = q.module_id
                    WHERE q.status = 'published' AND q.published_version_no IS NOT NULL
                    ORDER BY q.updated_at DESC LIMIT 5
                    """
                ).fetchall()
            ]
            today_review = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT rt.id, rt.id AS task_id, qv.stem AS title, rt.reason, a.score AS last_score
                    FROM review_tasks rt
                    JOIN questions q ON q.id = rt.question_id
                    JOIN attempts a ON a.id = rt.attempt_id
                    JOIN question_versions qv ON qv.question_id = q.id AND qv.version_no = a.question_version_no
                    WHERE rt.status = 'pending'
                    ORDER BY rt.generated_at DESC LIMIT 5
                    """
                ).fetchall()
            ]
            weak_points = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT id, title, mastery_level
                    FROM knowledge_points
                    ORDER BY mastery_level ASC, updated_at DESC LIMIT 5
                    """
                ).fetchall()
            ]
            recent_reviews = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT ar.id, qv.stem AS title, ar.score, ar.suggestion
                    FROM ai_reviews ar
                    JOIN attempts a ON a.id = ar.attempt_id
                    JOIN questions q ON q.id = a.question_id
                    JOIN question_versions qv ON qv.question_id = q.id AND qv.version_no = a.question_version_no
                    WHERE ar.status = 'success'
                    ORDER BY ar.created_at DESC LIMIT 5
                    """
                ).fetchall()
            ]
            course_progress = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT c.id, c.name,
                           COALESCE(AVG(kp.mastery_level), 0) AS progress
                    FROM courses c
                    LEFT JOIN modules m ON m.course_id = c.id
                    LEFT JOIN knowledge_points kp ON kp.module_id = m.id
                    GROUP BY c.id
                    ORDER BY c.created_at ASC
                    """
                ).fetchall()
            ]
            trained = conn.execute("SELECT COUNT(*) FROM training_records").fetchone()[0]
            reviewed = conn.execute("SELECT COUNT(*) FROM review_tasks WHERE status = 'completed'").fetchone()[0]
        weekly_stats = [{"day": date.today().isoformat(), "trained": trained, "reviewed": reviewed}]
        return {
            "today_training": today_training,
            "today_review": today_review,
            "weak_points": weak_points,
            "recent_reviews": recent_reviews,
            "weekly_stats": weekly_stats,
            "today_completion": {"trained": trained, "reviewed": reviewed, "total": trained + len(today_review)},
            "course_progress": course_progress,
        }
