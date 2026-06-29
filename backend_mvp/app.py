from __future__ import annotations

import json
import sqlite3
import traceback

from backend_mvp.agent_adapter import AgentAdapter, FakeAgentAdapter, RealAgentAdapter
from backend_mvp.config import AppConfig
from backend_mvp.db import Database
from backend_mvp.errors import ApiError
from backend_mvp.file_store import FileStore
from backend_mvp.services import Services


def ok(data: dict, status: str = "200 OK"):
    return status, {"success": True, "data": data, "error": None}


def fail(code: str, message: str, detail: str, status: str):
    return status, {"success": False, "data": None, "error": {"code": code, "message": message, "detail": detail}}


CORS_HEADERS = [
    ("Access-Control-Allow-Origin", "*"),
    ("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS"),
    ("Access-Control-Allow-Headers", "Content-Type, X-Agent-Provider"),
]


def json_response(start_response, status: str, payload: dict):
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response(status, [("Content-Type", "application/json; charset=utf-8"), *CORS_HEADERS])
    return [encoded]


def read_json(environ) -> dict:
    length = int(environ.get("CONTENT_LENGTH") or "0")
    raw = environ["wsgi.input"].read(length) if length else b"{}"
    if not raw:
        return {}
    return json.loads(raw.decode("utf-8"))


def create_app(config: AppConfig):
    config.ensure_dirs()
    file_store = FileStore(config.data_dir)
    db = Database(config.db_path)

    adapters: dict[str, AgentAdapter] = {}

    def get_adapter(provider: str):
        adapter = adapters.get(provider)
        if adapter is None:
            adapter = (
                FakeAgentAdapter(file_store, config.agent_cli, provider)
                if provider == "fake"
                else RealAgentAdapter(file_store, config.agent_cli, provider)
            )
            adapters[provider] = adapter
        return adapter

    def app(environ, start_response):
        method = environ["REQUEST_METHOD"].upper()
        path = environ.get("PATH_INFO", "")
        if method == "OPTIONS":
            start_response("200 OK", CORS_HEADERS)
            return []
        try:
            body = read_json(environ) if method in {"POST", "PATCH"} else {}
            if "HTTP_X_AGENT_PROVIDER" in environ:
                body = {**body, "provider": environ["HTTP_X_AGENT_PROVIDER"]}
            provider = body.get("provider") or config.default_provider
            services = Services(db, file_store, get_adapter(provider))
            status, payload = dispatch(services, config, method, path, body)
        except FileNotFoundError as exc:
            status, payload = fail("FILE_NOT_FOUND", "导入文件不存在", str(exc), "404 Not Found")
        except ApiError as exc:
            status, payload = fail(exc.code, exc.message, exc.detail, exc.status)
        except sqlite3.IntegrityError as exc:
            detail = str(exc)
            status, payload = fail("NOT_FOUND", "关联资源不存在", detail, "404 Not Found")
        except ValueError as exc:
            status, payload = fail("VALIDATION_FAILED", "请求参数不合法", str(exc), "422 Unprocessable Entity")
        except Exception as exc:  # ponytail: keep one fallback for the whole app, split only when failure modes multiply.
            status, payload = fail("INTERNAL_ERROR", "服务内部错误", f"{exc}\n{traceback.format_exc()}", "500 Internal Server Error")
        return json_response(start_response, status, payload)

    return app


def dispatch(services: Services, config: AppConfig, method: str, path: str, body: dict):
    parts = [part for part in path.split("/") if part]
    if method == "GET" and path == "/health":
        return ok(services.health(config))
    if method == "POST" and path == "/courses":
        if not body.get("name"):
            return fail("VALIDATION_FAILED", "课程名不能为空", "name is required", "422 Unprocessable Entity")
        return ok(services.create_course(body), "201 Created")
    if method == "GET" and path == "/courses":
        return ok(services.list_courses())
    if len(parts) == 2 and parts[0] == "courses" and method == "PATCH":
        course = services.update_course(parts[1], body)
        return ok(course) if course else fail("NOT_FOUND", "课程不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "archive" and method == "POST":
        course = services.archive_course(parts[1])
        return ok(course) if course else fail("NOT_FOUND", "课程不存在", parts[1], "404 Not Found")
    if len(parts) == 2 and parts[0] == "courses" and method == "GET":
        course = services.get_course(parts[1])
        return ok(course) if course else fail("NOT_FOUND", "课程不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "modules" and method == "POST":
        if not body.get("title"):
            return fail("VALIDATION_FAILED", "章节名不能为空", "title is required", "422 Unprocessable Entity")
        return ok(services.create_module(parts[1], body), "201 Created")
    if len(parts) == 2 and parts[0] == "modules" and method == "PATCH":
        module = services.update_module(parts[1], body)
        return ok(module) if module else fail("NOT_FOUND", "章节不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "modules" and parts[2] == "knowledge-points" and method == "POST":
        if not body.get("title"):
            return fail("VALIDATION_FAILED", "知识点名不能为空", "title is required", "422 Unprocessable Entity")
        return ok(services.create_knowledge_point(parts[1], body), "201 Created")
    if len(parts) == 2 and parts[0] == "knowledge-points" and method == "PATCH":
        point = services.update_knowledge_point(parts[1], body)
        return ok(point) if point else fail("NOT_FOUND", "知识点不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "import" and method == "POST":
        if not body.get("source_path"):
            return fail("VALIDATION_FAILED", "导入路径不能为空", "source_path is required", "422 Unprocessable Entity")
        return ok(services.import_course_markdown(parts[1], body))
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "generate-questions" and method == "POST":
        return ok(services.generate_questions(parts[1], body))
    if len(parts) == 2 and parts[0] == "questions" and method == "GET":
        question = services.get_question(parts[1])
        return ok(question) if question else fail("NOT_FOUND", "题目不存在", parts[1], "404 Not Found")
    if len(parts) == 2 and parts[0] == "questions" and method == "PATCH":
        question = services.update_question(parts[1], body)
        return ok(question) if question else fail("NOT_FOUND", "题目不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "questions" and parts[2] == "publish" and method == "POST":
        question = services.publish_question(parts[1])
        return ok(question) if question else fail("NOT_FOUND", "题目不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "questions" and parts[2] == "attempts" and method == "POST":
        if not body.get("answer_text"):
            return fail("VALIDATION_FAILED", "答案不能为空", "answer_text is required", "422 Unprocessable Entity")
        return ok(services.create_attempt(parts[1], body), "201 Created")
    if len(parts) == 2 and parts[0] == "attempts" and method == "GET":
        attempt = services.get_attempt(parts[1])
        return ok(attempt) if attempt else fail("NOT_FOUND", "作答不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "attempts" and parts[2] == "review" and method == "POST":
        status_code, data = services.review_attempt(parts[1], body)
        if status_code != 200:
            return fail(data["code"], data["message"], data["detail"], "422 Unprocessable Entity")
        return ok(data)
    if method == "GET" and path == "/review/today":
        return ok(services.list_review_today())
    if len(parts) == 3 and parts[0] == "review" and parts[2] == "complete" and method == "POST":
        task = services.complete_review(parts[1], body)
        return ok(task) if task else fail("NOT_FOUND", "复习任务不存在", parts[1], "404 Not Found")
    if len(parts) == 3 and parts[0] == "review" and parts[2] == "skip" and method == "POST":
        task = services.skip_review(parts[1], body)
        return ok(task) if task else fail("NOT_FOUND", "复习任务不存在", parts[1], "404 Not Found")
    if method == "GET" and path == "/records":
        return ok(services.list_records())
    if method == "POST" and path == "/evidence":
        return ok(services.create_evidence(body), "201 Created")
    if method == "GET" and path == "/dashboard":
        return ok(services.dashboard())
    return fail("NOT_FOUND", "接口不存在", path, "404 Not Found")
