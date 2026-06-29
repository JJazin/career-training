import io
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from backend.agent_adapter import AdapterResult, RealAgentAdapter
from backend.app import create_app
from backend.config import AppConfig
from backend.file_store import FileStore


class TestClient:
    def __init__(self, app):
        self.app = app

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, payload):
        return self.request("POST", path, payload)

    def patch(self, path, payload):
        return self.request("PATCH", path, payload)

    def request(self, method, path, payload=None):
        body = json.dumps(payload or {}).encode("utf-8")
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": "",
            "SERVER_NAME": "testserver",
            "SERVER_PORT": "80",
            "SERVER_PROTOCOL": "HTTP/1.1",
            "wsgi.version": (1, 0),
            "wsgi.url_scheme": "http",
            "wsgi.input": io.BytesIO(body),
            "wsgi.errors": io.StringIO(),
            "wsgi.multithread": False,
            "wsgi.multiprocess": False,
            "wsgi.run_once": False,
            "CONTENT_LENGTH": str(len(body)),
            "CONTENT_TYPE": "application/json",
        }
        captured = {}
        written = []

        def start_response(status, headers):
            captured["status"] = int(status.split()[0])
            captured["headers"] = headers
            return written.append

        result = self.app(environ, start_response)
        response_body = b"".join([*written, *result])
        captured["json"] = json.loads(response_body.decode("utf-8"))
        captured["body"] = response_body
        return captured


class BackendApiTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = Path(tempfile.mkdtemp(prefix="career-training-"))
        self.data_dir = self.tempdir / "data"
        self.imports_dir = self.tempdir / "imports"
        self.imports_dir.mkdir(parents=True)
        self.sample_markdown_path = self.imports_dir / "network.md"
        self.sample_markdown_path.write_text(
            "# 传输层\n- 三次握手\n- 四次挥手\n## HTTP\n- 请求报文\n",
            encoding="utf-8",
        )
        config = AppConfig(
            data_dir=self.data_dir,
            db_path=self.tempdir / "app.sqlite3",
            agent_cli="python3",
            default_provider="fake",
        )
        self.client = TestClient(create_app(config))

    def tearDown(self):
        shutil.rmtree(self.tempdir)

    def create_course(self, name):
        response = self.client.post("/courses", {"name": name})
        self.assertTrue(response["json"]["success"])
        return response["json"]["data"]

    def create_module(self, course_id, title):
        response = self.client.post(f"/courses/{course_id}/modules", {"title": title})
        self.assertTrue(response["json"]["success"])
        return response["json"]["data"]

    def create_knowledge_point(self, module_id, title):
        response = self.client.post(
            f"/modules/{module_id}/knowledge-points",
            {"title": title},
        )
        self.assertTrue(response["json"]["success"])
        return response["json"]["data"]

    def create_question(self, course_id, module_id, knowledge_point_ids):
        generated = self.client.post(
            f"/courses/{course_id}/generate-questions",
            {
                "module_id": module_id,
                "knowledge_point_ids": knowledge_point_ids,
                "question_type": "short_answer",
                "difficulty": "medium",
                "count": 2,
            },
        )
        self.assertTrue(generated["json"]["success"])
        return generated["json"]["data"]["items"][0]

    def create_attempt(self, question_id, answer_text="answer"):
        response = self.client.post(
            f"/questions/{question_id}/attempts",
            {"answer_text": answer_text, "answer_format": "markdown"},
        )
        self.assertTrue(response["json"]["success"])
        return response["json"]["data"]

    def test_health_returns_runtime_checks(self):
        response = self.client.get("/health")
        self.assertEqual(response["status"], 200)
        self.assertTrue(response["json"]["success"])
        self.assertEqual(response["json"]["data"]["status"], "ok")
        self.assertTrue(response["json"]["data"]["checks"]["data_dir_writable"])
        self.assertTrue(response["json"]["data"]["checks"]["sqlite_ready"])
        self.assertTrue(response["json"]["data"]["checks"]["agent_cli_ready"])
        self.assertTrue(response["json"]["data"]["checks"]["provider_configured"])

    def test_response_returns_json_body(self):
        response = self.client.get("/health")
        self.assertGreater(len(response["body"]), 0)
        self.assertTrue(response["json"]["success"])


    def test_create_course_then_list_courses(self):
        created = self.client.post("/courses", {"name": "计算机基础"})
        self.assertEqual(created["status"], 201)
        listed = self.client.get("/courses")
        self.assertEqual(len(listed["json"]["data"]["items"]), 1)
        self.assertEqual(listed["json"]["data"]["items"][0]["name"], "计算机基础")
        archived = self.client.post(
            f"/courses/{created['json']['data']['id']}/archive",
            {},
        )
        self.assertEqual(archived["status"], 200)
        self.assertEqual(archived["json"]["data"]["status"], "archived")

    def test_course_detail_returns_modules_and_knowledge_points(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        self.create_knowledge_point(module["id"], "三次握手")
        detail = self.client.get(f"/courses/{course['id']}")
        self.assertEqual(detail["status"], 200)
        self.assertEqual(detail["json"]["data"]["modules"][0]["title"], "TCP")
        self.assertEqual(
            detail["json"]["data"]["modules"][0]["knowledge_points"][0]["title"],
            "三次握手",
        )

    def test_import_markdown_creates_draft_structure_without_partial_writes(self):
        course = self.create_course("网络协议")
        imported = self.client.post(
            f"/courses/{course['id']}/import",
            {"source_path": str(self.sample_markdown_path)},
        )
        self.assertEqual(imported["status"], 200)
        detail = self.client.get(f"/courses/{course['id']}")
        self.assertGreaterEqual(len(detail["json"]["data"]["modules"]), 2)
        self.assertEqual(detail["json"]["data"]["modules"][0]["title"], "传输层")
        self.assertEqual(
            detail["json"]["data"]["modules"][0]["knowledge_points"][0]["title"],
            "三次握手",
        )

    def test_generate_questions_creates_drafts_and_raw_output(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        generated = self.client.post(
            f"/courses/{course['id']}/generate-questions",
            {
                "module_id": module["id"],
                "knowledge_point_ids": [point["id"]],
                "question_type": "short_answer",
                "difficulty": "medium",
                "count": 2,
            },
        )
        self.assertEqual(generated["status"], 200)
        items = generated["json"]["data"]["items"]
        self.assertEqual(len(items), 2)
        self.assertTrue(items[0]["raw_output_path"])
        self.assertEqual(items[0]["status"], "draft")

    def test_edit_then_publish_question_freezes_published_version(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        question = self.create_question(course["id"], module["id"], [point["id"]])
        updated = self.client.patch(
            f"/questions/{question['id']}",
            {"stem": "编辑后的题目", "reference_answer": "编辑后的参考答案"},
        )
        self.assertEqual(updated["status"], 200)
        published = self.client.post(f"/questions/{question['id']}/publish", {})
        self.assertEqual(published["status"], 200)
        fetched = self.client.get(f"/questions/{question['id']}")
        self.assertEqual(fetched["json"]["data"]["status"], "published")
        self.assertEqual(fetched["json"]["data"]["stem"], "编辑后的题目")
        self.assertEqual(fetched["json"]["data"]["published_version_no"], 2)

    def test_failed_review_keeps_attempt_queryable(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        question = self.create_question(course["id"], module["id"], [point["id"]])
        self.client.post(f"/questions/{question['id']}/publish", {})
        attempt = self.create_attempt(question["id"], "第一次作答")
        review = self.client.post(
            f"/attempts/{attempt['id']}/review",
            {"simulate_failure": True},
        )
        fetched = self.client.get(f"/attempts/{attempt['id']}")
        self.assertEqual(review["status"], 422)
        self.assertFalse(review["json"]["success"])
        self.assertEqual(fetched["json"]["data"]["id"], attempt["id"])
        self.assertEqual(fetched["json"]["data"]["submit_status"], "submitted")

    def test_draft_question_cannot_create_attempt(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        question = self.create_question(course["id"], module["id"], [point["id"]])
        attempt = self.client.post(
            f"/questions/{question['id']}/attempts",
            {"answer_text": "draft 不该能作答", "answer_format": "markdown"},
        )
        self.assertEqual(attempt["status"], 422)
        self.assertFalse(attempt["json"]["success"])
        self.assertEqual(attempt["json"]["error"]["code"], "QUESTION_NOT_PUBLISHED")

    def test_successful_review_creates_review_task_and_training_record(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        question = self.create_question(course["id"], module["id"], [point["id"]])
        self.client.post(f"/questions/{question['id']}/publish", {})
        attempt = self.create_attempt(question["id"], "第二次作答")
        review = self.client.post(f"/attempts/{attempt['id']}/review", {})
        records = self.client.get("/records")
        today = self.client.get("/review/today")
        self.assertEqual(review["status"], 200)
        self.assertEqual(review["json"]["data"]["status"], "success")
        self.assertGreaterEqual(len(records["json"]["data"]["items"]), 1)
        self.assertGreaterEqual(len(today["json"]["data"]["items"]), 1)
        self.assertTrue(today["json"]["data"]["items"][0]["reason"])

    def test_complete_review_updates_status_and_mastery(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        question = self.create_question(course["id"], module["id"], [point["id"]])
        self.client.post(f"/questions/{question['id']}/publish", {})
        attempt = self.create_attempt(question["id"], "待复习作答")
        self.client.post(f"/attempts/{attempt['id']}/review", {})
        today = self.client.get("/review/today")
        task = today["json"]["data"]["items"][0]
        completed = self.client.post(
            f"/review/{task['id']}/complete",
            {"score": 88, "note": "复习完成"},
        )
        self.assertEqual(completed["status"], 200)
        self.assertEqual(completed["json"]["data"]["status"], "completed")
        detail = self.client.get(f"/courses/{course['id']}")
        self.assertGreaterEqual(
            detail["json"]["data"]["modules"][0]["knowledge_points"][0]["mastery_level"],
            88,
        )

    def test_attempt_and_history_use_published_version_after_later_edit(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        question = self.create_question(course["id"], module["id"], [point["id"]])
        self.client.patch(
            f"/questions/{question['id']}",
            {"stem": "正式发布版本", "reference_answer": "正式答案"},
        )
        self.client.post(f"/questions/{question['id']}/publish", {})
        self.client.patch(
            f"/questions/{question['id']}",
            {"stem": "发布后的新草稿", "reference_answer": "草稿答案"},
        )
        attempt = self.create_attempt(question["id"], "版本冻结作答")
        review = self.client.post(f"/attempts/{attempt['id']}/review", {})
        self.assertEqual(review["status"], 200)
        fetched_attempt = self.client.get(f"/attempts/{attempt['id']}")
        self.assertEqual(fetched_attempt["json"]["data"]["question_version_no"], 2)
        review_today = self.client.get("/review/today")
        self.assertEqual(review_today["json"]["data"]["items"][0]["stem"], "正式发布版本")
        records = self.client.get("/records")
        self.assertEqual(records["json"]["data"]["items"][0]["stem"], "正式发布版本")
        dashboard = self.client.get("/dashboard")
        self.assertEqual(dashboard["json"]["data"]["today_training"][0]["title"], "正式发布版本")
        self.assertEqual(dashboard["json"]["data"]["today_review"][0]["title"], "正式发布版本")

    def test_records_and_dashboard_are_renderable(self):
        course = self.create_course("网络协议")
        module = self.create_module(course["id"], "TCP")
        point = self.create_knowledge_point(module["id"], "三次握手")
        question = self.create_question(course["id"], module["id"], [point["id"]])
        self.client.post(f"/questions/{question['id']}/publish", {})
        attempt = self.create_attempt(question["id"], "证据作答")
        self.client.post(f"/attempts/{attempt['id']}/review", {})
        records = self.client.get("/records")
        record = records["json"]["data"]["items"][0]
        evidence = self.client.post(
            "/evidence",
            {
                "training_record_id": record["id"],
                "title": "网络协议训练证据",
                "content": "完成一次问答与讲评",
                "can_be_resume_line": True,
            },
        )
        dashboard = self.client.get("/dashboard")
        self.assertEqual(evidence["status"], 201)
        self.assertTrue(evidence["json"]["success"])
        self.assertIn("today_training", dashboard["json"]["data"])
        self.assertIn("today_review", dashboard["json"]["data"])
        self.assertIn("weak_points", dashboard["json"]["data"])

    def test_invalid_ids_return_not_found(self):
        generate = self.client.post(
            "/courses/missing/generate-questions",
            {"module_id": "missing", "count": 1},
        )
        review = self.client.post("/attempts/missing/review", {})
        evidence = self.client.post(
            "/evidence",
            {
                "training_record_id": "missing",
                "title": "bad",
                "content": "bad",
            },
        )
        self.assertEqual(generate["status"], 404)
        self.assertEqual(review["status"], 404)
        self.assertEqual(evidence["status"], 404)

    def test_request_provider_selects_adapter_per_call(self):
        calls: list[tuple[str, str]] = []

        def fake_run(self, command, payload, kind):
            calls.append((self.provider, kind))
            return AdapterResult(
                status="success",
                exit_code=0,
                parsed_output={
                    "items": [
                        {
                            "stem": "provider 题目",
                            "reference_answer": "答案",
                            "scoring_rubric": "rubric",
                            "question_type": "short_answer",
                            "difficulty": "medium",
                        }
                    ]
                } if kind == "generate" else {"score": 90, "mistake_reason": "ok", "suggestion": "ok", "summary": "ok"},
                error_message=None,
                request_payload_path="/tmp/request.json",
                response_payload_path="/tmp/response.json",
                started_at="2026-01-01T00:00:00+00:00",
                finished_at="2026-01-01T00:00:00+00:00",
                command_line="cli",
                raw_output_text="{}",
            )

        with patch("backend.agent_adapter.RealAgentAdapter._run", new=fake_run):
            config = AppConfig(
                data_dir=self.data_dir,
                db_path=self.tempdir / "real-provider.sqlite3",
                agent_cli="python3",
                default_provider="kimi",
            )
            client = TestClient(create_app(config))
            course_resp = client.post("/courses", {"name": "网络协议"})
            course = course_resp["json"]["data"]
            module = client.post(f"/courses/{course['id']}/modules", {"title": "TCP"})["json"]["data"]
            point = client.post(f"/modules/{module['id']}/knowledge-points", {"title": "三次握手"})["json"]["data"]
            generated = client.post(
                f"/courses/{course['id']}/generate-questions",
                {
                    "module_id": module["id"],
                    "knowledge_point_ids": [point["id"]],
                    "count": 1,
                },
            )
            self.assertEqual(generated["status"], 200)
            question = generated["json"]["data"]["items"][0]
            client.post(f"/questions/{question['id']}/publish", {})
            attempt = client.post(
                f"/questions/{question['id']}/attempts",
                {"answer_text": "provider 作答"},
            )["json"]["data"]
            reviewed = client.post(
                f"/attempts/{attempt['id']}/review",
                {"provider": "codewhale"},
            )
            self.assertEqual(reviewed["status"], 200)

        self.assertEqual(calls[0][0], "kimi")
        self.assertEqual(calls[1][0], "codewhale")

    def test_generate_questions_reports_agent_failure(self):
        def fake_run(self, command, payload, kind):
            return AdapterResult(
                status="failed",
                exit_code=2,
                parsed_output=None,
                error_message="agent failed",
                request_payload_path="/tmp/request.json",
                response_payload_path="/tmp/response.json",
                started_at="2026-01-01T00:00:00+00:00",
                finished_at="2026-01-01T00:00:00+00:00",
                command_line="cli",
                raw_output_text="agent failed",
            )

        with patch("backend.agent_adapter.RealAgentAdapter._run", new=fake_run):
            config = AppConfig(
                data_dir=self.data_dir,
                db_path=self.tempdir / "real-generate-failure.sqlite3",
                agent_cli="python3",
                default_provider="kimi",
            )
            client = TestClient(create_app(config))
            course = client.post("/courses", {"name": "网络协议"})["json"]["data"]
            module = client.post(f"/courses/{course['id']}/modules", {"title": "TCP"})["json"]["data"]
            point = client.post(f"/modules/{module['id']}/knowledge-points", {"title": "三次握手"})["json"]["data"]
            generated = client.post(
                f"/courses/{course['id']}/generate-questions",
                {
                    "module_id": module["id"],
                    "knowledge_point_ids": [point["id"]],
                    "count": 1,
                },
            )

        self.assertEqual(generated["status"], 422)
        self.assertFalse(generated["json"]["success"])
        self.assertEqual(generated["json"]["error"]["code"], "AI_CALL_FAILED")
        self.assertEqual(generated["json"]["error"]["detail"], "agent failed")

    def test_real_adapter_executes_cli_and_passes_provider(self):
        script = self.tempdir / "agent_cli.py"
        script.write_text(
            """#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

payload_path = Path(sys.argv[2])
response_path = Path(sys.argv[3])
payload = json.loads(payload_path.read_text(encoding='utf-8'))
kind = sys.argv[1]
response = {
    'items': [{
        'stem': f"{kind}:{os.environ['CAREER_TRAINING_AGENT_PROVIDER']}",
        'reference_answer': payload.get('module_title', 'ans'),
        'scoring_rubric': 'rubric',
        'question_type': 'short_answer',
        'difficulty': 'medium',
    }]
} if kind == 'agent-generate' else {
    'score': 91,
    'mistake_reason': os.environ['CAREER_TRAINING_AGENT_PROVIDER'],
    'suggestion': 'keep going',
    'summary': 'ok',
}
response_path.write_text(json.dumps(response, ensure_ascii=False), encoding='utf-8')
""",
            encoding="utf-8",
        )
        script.chmod(0o755)
        adapter = RealAgentAdapter(FileStore(self.data_dir), str(script), "kimi")

        generated = adapter.generate_questions({"module_title": "TCP"})
        reviewed = adapter.review_attempt({"answer_text": "答案"})

        self.assertEqual(generated.status, "success")
        self.assertIn("kimi", generated.parsed_output["items"][0]["stem"])
        self.assertTrue(Path(generated.request_payload_path).exists())
        self.assertTrue(Path(generated.response_payload_path).exists())
        self.assertEqual(reviewed.status, "success")
        self.assertEqual(reviewed.parsed_output["mistake_reason"], "kimi")
        self.assertTrue(Path(reviewed.request_payload_path).exists())
        self.assertTrue(Path(reviewed.response_payload_path).exists())
        self.assertIn("items", json.loads(Path(generated.response_payload_path).read_text(encoding="utf-8")))
        self.assertEqual(
            json.loads(Path(reviewed.response_payload_path).read_text(encoding="utf-8"))["mistake_reason"],
            "kimi",
        )

    def test_real_adapter_parses_codex_exec_jsonl(self):
        adapter = RealAgentAdapter(FileStore(self.data_dir), "codex", "claude-codex")
        parsed = adapter._parse_codex_json(
            "\n".join(
                [
                    json.dumps({"type": "thread.started", "thread_id": "t"}),
                    json.dumps(
                        {
                            "type": "item.completed",
                            "item": {
                                "type": "agent_message",
                                "text": json.dumps({"items": [{"stem": "codex smoke"}]}),
                            },
                        }
                    ),
                ]
            )
        )

        self.assertEqual(parsed["items"][0]["stem"], "codex smoke")
