from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from backend_mvp.file_store import FileStore


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


@dataclass(slots=True)
class AdapterResult:
    status: str
    exit_code: int
    parsed_output: dict | None
    error_message: str | None
    request_payload_path: str
    response_payload_path: str
    started_at: str
    finished_at: str
    command_line: str
    raw_output_text: str


class FakeAgentAdapter:
    def __init__(self, file_store: FileStore, cli_name: str, provider: str):
        self.file_store = file_store
        self.cli_name = cli_name
        self.provider = provider

    def generate_questions(self, payload: dict) -> AdapterResult:
        started_at = utc_now()
        items = []
        count = int(payload.get("count", 1))
        module_title = payload.get("module_title") or "章节"
        knowledge_point_titles = payload.get("knowledge_point_titles") or ["知识点"]
        question_type = payload.get("question_type") or "short_answer"
        difficulty = payload.get("difficulty") or "medium"
        for index in range(count):
            point_title = knowledge_point_titles[index % len(knowledge_point_titles)]
            items.append(
                {
                    "stem": f"{module_title} - {point_title} - 练习题 {index + 1}",
                    "reference_answer": f"围绕 {point_title} 的参考答案",
                    "scoring_rubric": "1. 关键概念 2. 过程说明 3. 风险意识",
                    "question_type": question_type,
                    "difficulty": difficulty,
                }
            )
        raw_output = {"items": items}
        request_payload_path = self.file_store.write_json("agent_requests", payload)
        response_payload_path = self.file_store.write_json("agent_responses", raw_output)
        finished_at = utc_now()
        return AdapterResult(
            status="success",
            exit_code=0,
            parsed_output=raw_output,
            error_message=None,
            request_payload_path=request_payload_path,
            response_payload_path=response_payload_path,
            started_at=started_at,
            finished_at=finished_at,
            command_line=f"{self.cli_name} question-generate",
            raw_output_text=str(raw_output),
        )

    def review_attempt(self, payload: dict) -> AdapterResult:
        started_at = utc_now()
        request_payload_path = self.file_store.write_json("agent_requests", payload)
        if payload.get("simulate_failure"):
            raw_output = {"error": "AI 讲评失败"}
            response_payload_path = self.file_store.write_json("agent_responses", raw_output)
            finished_at = utc_now()
            return AdapterResult(
                status="failed",
                exit_code=1,
                parsed_output=None,
                error_message="AI 讲评失败",
                request_payload_path=request_payload_path,
                response_payload_path=response_payload_path,
                started_at=started_at,
                finished_at=finished_at,
                command_line=f"{self.cli_name} review",
                raw_output_text=str(raw_output),
            )

        answer_text = payload.get("answer_text", "")
        score = 78 if len(answer_text) < 20 else 88
        raw_output = {
            "score": score,
            "mistake_reason": "关键点覆盖不足" if score < 80 else "表达可再压缩",
            "suggestion": "补充协议过程和异常场景",
            "summary": "完成一次结构化作答",
        }
        response_payload_path = self.file_store.write_json("agent_responses", raw_output)
        finished_at = utc_now()
        return AdapterResult(
            status="success",
            exit_code=0,
            parsed_output=raw_output,
            error_message=None,
            request_payload_path=request_payload_path,
            response_payload_path=response_payload_path,
            started_at=started_at,
            finished_at=finished_at,
            command_line=f"{self.cli_name} review",
            raw_output_text=str(raw_output),
        )

