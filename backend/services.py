from __future__ import annotations

import json
import shutil
from pathlib import Path

from backend.agent_adapter import FakeAgentAdapter
from backend.db import Database
from backend.errors import ApiError
from backend.file_store import FileStore


class Services:
    def __init__(self, db: Database, file_store: FileStore, adapter):
        self.db = db
        self.file_store = file_store
        self.adapter = adapter

    def health(self, config) -> dict:
        config.ensure_dirs()
        sqlite_ready = self.db.is_ready()
        agent_cli_ready = bool(shutil.which(config.agent_cli) or Path(config.agent_cli).exists())
        provider_configured = bool(config.default_provider)
        return {
            "status": "ok",
            "checks": {
                "data_dir_writable": config.data_dir.exists() and config.data_dir.is_dir(),
                "sqlite_ready": sqlite_ready,
                "agent_cli_ready": agent_cli_ready,
                "provider_configured": provider_configured,
            },
        }

    def create_course(self, payload: dict) -> dict:
        return self.db.create_course(payload)

    def update_course(self, course_id: str, payload: dict) -> dict | None:
        return self.db.update_course(course_id, payload)

    def list_courses(self) -> dict:
        return {"items": self.db.list_courses()}

    def archive_course(self, course_id: str) -> dict | None:
        return self.db.archive_course(course_id)

    def get_course(self, course_id: str) -> dict | None:
        course = self.db.get_course(course_id)
        if course is None:
            return None
        points_by_module: dict[str, list[dict]] = {}
        for point in course["knowledge_points"]:
            points_by_module.setdefault(point["module_id"], []).append(point)
        modules = []
        for module in course["modules"]:
            modules.append({**module, "knowledge_points": points_by_module.get(module["id"], [])})
        return {
            **{key: value for key, value in course.items() if key not in {"modules", "knowledge_points"}},
            "modules": modules,
        }

    def create_module(self, course_id: str, payload: dict) -> dict:
        return self.db.create_module(course_id, payload)

    def update_module(self, module_id: str, payload: dict) -> dict | None:
        return self.db.update_module(module_id, payload)

    def create_knowledge_point(self, module_id: str, payload: dict) -> dict:
        return self.db.create_knowledge_point(module_id, payload)

    def update_knowledge_point(self, point_id: str, payload: dict) -> dict | None:
        return self.db.update_knowledge_point(point_id, payload)

    def import_course_markdown(self, course_id: str, payload: dict) -> dict:
        source_path = payload["source_path"]
        markdown_text = Path(source_path).read_text(encoding="utf-8")
        result = self.db.import_markdown(course_id, markdown_text, source_path)
        result["source_path"] = self.file_store.copy_in(source_path, "imports")
        return result

    def generate_questions(self, course_id: str, payload: dict) -> dict:
        module = self.db.get_module(payload["module_id"])
        if module is None or module["course_id"] != course_id:
            raise ApiError("404 Not Found", "NOT_FOUND", "章节不存在", payload["module_id"])
        knowledge_points = [
            self.db.get_knowledge_point(point_id)
            for point_id in payload.get("knowledge_point_ids") or []
        ]
        if any(item is None for item in knowledge_points):
            missing = next(point_id for point_id, item in zip(payload.get("knowledge_point_ids") or [], knowledge_points) if item is None)
            raise ApiError("404 Not Found", "NOT_FOUND", "知识点不存在", missing)
        if not knowledge_points:
            knowledge_points = self.db.list_knowledge_points(payload["module_id"])
        question_type = payload.get("question_type", "short_answer")
        if isinstance(question_type, list):
            question_type = question_type[0] if question_type else "short_answer"
        adapter_payload = {
            "course_id": course_id,
            "module_id": payload["module_id"],
            "module_title": module["title"],
            "knowledge_point_titles": [item["title"] for item in knowledge_points if item],
            "question_type": question_type,
            "difficulty": payload.get("difficulty", "medium"),
            "count": payload.get("count", 1),
        }
        job_id = self.db.create_job(course_id, "generate_questions", json.dumps(adapter_payload, ensure_ascii=False))
        result = self.adapter.generate_questions(adapter_payload)
        self.db.log_agent_invocation(job_id, self.adapter.provider, self.adapter.cli_name, result)
        if result.status != "success" or result.parsed_output is None:
            self.db.finish_job(job_id, "failed", result.error_message)
            raise ApiError(
                "422 Unprocessable Entity",
                "AI_CALL_FAILED",
                "AI 出题失败",
                result.error_message or "agent returned no parsed output",
            )
        items = []
        for generated in result.parsed_output["items"]:
            question = self.db.create_question(
                {
                    "course_id": course_id,
                    "module_id": payload["module_id"],
                    "question_type": generated["question_type"],
                    "difficulty": generated["difficulty"],
                    "status": "draft",
                },
                {
                    "stem": generated["stem"],
                    "reference_answer": generated["reference_answer"],
                    "scoring_rubric": generated["scoring_rubric"],
                    "source_type": "generated",
                    "raw_generation_text": result.raw_output_text,
                    "raw_generation_path": result.response_payload_path,
                    "prompt_path": result.request_payload_path,
                },
                [item["id"] for item in knowledge_points if item],
            )
            items.append(question)
        self.db.finish_job(job_id, "success")
        return {"items": items}

    def get_question(self, question_id: str) -> dict | None:
        return self.db.get_question(question_id)

    def update_question(self, question_id: str, payload: dict) -> dict | None:
        return self.db.update_question(question_id, payload)

    def publish_question(self, question_id: str) -> dict | None:
        return self.db.publish_question(question_id)

    def create_attempt(self, question_id: str, payload: dict) -> dict:
        question = self.db.get_question(question_id)
        if question is None:
            raise ApiError("404 Not Found", "NOT_FOUND", "题目不存在", question_id)
        if question["status"] != "published" or question["published_version_no"] is None:
            raise ApiError("422 Unprocessable Entity", "QUESTION_NOT_PUBLISHED", "题目尚未发布", "publish question first")
        return self.db.create_attempt(question_id, payload)

    def review_attempt(self, attempt_id: str, payload: dict) -> tuple[int, dict]:
        attempt = self.db.get_attempt(attempt_id)
        if attempt is None:
            raise ApiError("404 Not Found", "NOT_FOUND", "作答不存在", attempt_id)
        job_id = self.db.create_job(None, "review_attempt", json.dumps({"attempt_id": attempt_id, "provider": payload.get("provider")}, ensure_ascii=False))
        result = self.adapter.review_attempt({**payload, "answer_text": attempt["answer_text"]})
        self.db.log_agent_invocation(job_id, self.adapter.provider, self.adapter.cli_name, result)
        review = self.db.create_ai_review(attempt_id, self.adapter.provider, result, result.parsed_output)
        if result.status != "success":
            self.db.finish_job(job_id, "failed", result.error_message)
            return 422, {
                "code": "AI_CALL_FAILED",
                "message": "AI 讲评失败",
                "detail": "可重试，作答已保存",
            }
        self.db.finish_job(job_id, "success")
        score = result.parsed_output.get("score")
        priority = "high" if (score or 0) < 80 else "medium"
        reason = "低分题优先复习" if (score or 0) < 80 else "到期复习"
        record = self.db.create_training_record(attempt_id, review["id"], result.parsed_output.get("summary", ""))
        self.db.create_review_task(attempt_id, reason, priority, score)
        return 200, {**review, "training_record_id": record["id"]}

    def get_attempt(self, attempt_id: str) -> dict | None:
        return self.db.get_attempt(attempt_id)

    def list_review_today(self) -> dict:
        return {"items": self.db.list_review_today()}

    def complete_review(self, task_id: str, payload: dict) -> dict | None:
        return self.db.complete_review(task_id, payload.get("score"), payload.get("note"))

    def skip_review(self, task_id: str, payload: dict) -> dict | None:
        return self.db.skip_review(task_id, payload.get("reason"))

    def list_records(self) -> dict:
        return {"items": self.db.list_records()}

    def create_evidence(self, payload: dict) -> dict:
        if not payload.get("training_record_id"):
            raise ApiError("422 Unprocessable Entity", "VALIDATION_FAILED", "训练记录不能为空", "training_record_id is required")
        return self.db.create_evidence(payload)

    def dashboard(self) -> dict:
        data = self.db.dashboard()
        data["today_trainings"] = data["today_training"]
        data["today_reviews"] = data["today_review"]
        return data
