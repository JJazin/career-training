from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from wsgiref.simple_server import make_server

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend_mvp.app import create_app
from backend_mvp.config import AppConfig


def request(method: str, url: str, payload: dict | None = None) -> dict:
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            body = response.read().decode("utf-8")
            return {"status": response.status, "json": json.loads(body)}
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8")
        return {"status": error.status, "json": json.loads(body)}


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="career-training-smoke-") as tmp:
        root = Path(tmp)
        sample_markdown = root / "network.md"
        sample_markdown.write_text("# 传输层\n- 三次握手\n- 四次挥手\n", encoding="utf-8")
        config = AppConfig(
            data_dir=root / "data",
            db_path=root / "career_training.sqlite3",
            agent_cli="python3",
            default_provider="fake",
        )
        app = create_app(config)
        server = make_server("127.0.0.1", 0, app)
        host, port = server.server_address
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        time.sleep(0.05)
        base = f"http://{host}:{port}"

        health = request("GET", f"{base}/health")
        assert health["status"] == 200

        course_names = ["计算机基础", "网络协议", "支付业务"]
        courses = [request("POST", f"{base}/courses", {"name": name})["json"]["data"] for name in course_names]

        module = request("POST", f"{base}/courses/{courses[1]['id']}/modules", {"title": "TCP"})["json"]["data"]
        point_one = request(
            "POST",
            f"{base}/modules/{module['id']}/knowledge-points",
            {"title": "三次握手"},
        )["json"]["data"]
        point_two = request(
            "POST",
            f"{base}/modules/{module['id']}/knowledge-points",
            {"title": "四次挥手"},
        )["json"]["data"]

        imported = request(
            "POST",
            f"{base}/courses/{courses[1]['id']}/import",
            {"source_path": str(sample_markdown)},
        )
        assert imported["status"] == 200

        generated = request(
            "POST",
            f"{base}/courses/{courses[1]['id']}/generate-questions",
            {
                "module_id": module["id"],
                "knowledge_point_ids": [point_one["id"], point_two["id"]],
                "question_type": "short_answer",
                "difficulty": "medium",
                "count": 2,
            },
        )
        assert generated["status"] == 200
        question = generated["json"]["data"]["items"][0]
        assert question["raw_output_path"]

        edited = request(
            "PATCH",
            f"{base}/questions/{question['id']}",
            {"stem": "编辑后的 smoke 题目", "reference_answer": "编辑后的答案"},
        )
        assert edited["status"] == 200
        published = request("POST", f"{base}/questions/{question['id']}/publish", {})
        assert published["status"] == 200

        attempt = request(
            "POST",
            f"{base}/questions/{question['id']}/attempts",
            {"answer_text": "这是一次 smoke 作答", "answer_format": "markdown"},
        )["json"]["data"]

        failed_review = request(
            "POST",
            f"{base}/attempts/{attempt['id']}/review",
            {"simulate_failure": True},
        )
        assert failed_review["status"] == 422
        attempt_after_failure = request("GET", f"{base}/attempts/{attempt['id']}")
        assert attempt_after_failure["status"] == 200

        success_review = request("POST", f"{base}/attempts/{attempt['id']}/review", {})
        assert success_review["status"] == 200

        review_today = request("GET", f"{base}/review/today")
        assert review_today["status"] == 200
        review_task = review_today["json"]["data"]["items"][0]
        assert review_task["reason"]

        completed = request(
            "POST",
            f"{base}/review/{review_task['id']}/complete",
            {"score": 90, "note": "smoke complete"},
        )
        assert completed["status"] == 200

        records = request("GET", f"{base}/records")
        assert records["status"] == 200
        record = records["json"]["data"]["items"][0]
        evidence = request(
            "POST",
            f"{base}/evidence",
            {
                "training_record_id": record["id"],
                "title": "网络协议 smoke 证据",
                "content": "完成创建课程到讲评的主链路",
                "can_be_resume_line": True,
            },
        )
        assert evidence["status"] == 201

        dashboard = request("GET", f"{base}/dashboard")
        assert dashboard["status"] == 200
        assert dashboard["json"]["data"]["today_training"]
        assert "today_review" in dashboard["json"]["data"]
        assert "weak_points" in dashboard["json"]["data"]
        assert "recent_reviews" in dashboard["json"]["data"]

        server.shutdown()
        thread.join(timeout=1)
        print("Smoke passed")


if __name__ == "__main__":
    main()
