from __future__ import annotations

from dataclasses import dataclass
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Protocol
from datetime import UTC, datetime

from backend.file_store import FileStore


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


class AgentAdapter(Protocol):
    provider: str
    cli_name: str

    def generate_questions(self, payload: dict) -> AdapterResult: ...
    def review_attempt(self, payload: dict) -> AdapterResult: ...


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


class RealAgentAdapter:
    def __init__(self, file_store: FileStore, cli_name: str, provider: str):
        self.file_store = file_store
        self.cli_name = cli_name
        self.provider = provider

    def _run(self, command: list[str], payload: dict, kind: str) -> AdapterResult:
        started_at = utc_now()
        request_payload_path = self.file_store.write_json("agent_requests", payload)
        payload_path = Path(request_payload_path)
        response_path = payload_path.with_name(f"{payload_path.stem}.response.json")
        if Path(self.cli_name).name == "codex":
            prompt = self._codex_prompt(kind, payload)
            command = [self.cli_name, "exec", "--json", "--skip-git-repo-check", "--cd", os.getcwd(), prompt]
        else:
            command = [self.cli_name, *command, str(payload_path), str(response_path)]
        env = os.environ.copy()
        env["CAREER_TRAINING_AGENT_PROVIDER"] = self.provider
        proc = subprocess.run(command, capture_output=True, text=True, env=env)
        finished_at = utc_now()
        if proc.returncode != 0:
            return AdapterResult(
                status="failed",
                exit_code=proc.returncode,
                parsed_output=None,
                error_message=(proc.stderr or proc.stdout or f"{kind} failed").strip(),
                request_payload_path=request_payload_path,
                response_payload_path=str(response_path),
                started_at=started_at,
                finished_at=finished_at,
                command_line=" ".join(command),
                raw_output_text=proc.stdout or proc.stderr or "",
            )
        if Path(self.cli_name).name == "codex":
            parsed_output = self._parse_codex_json(proc.stdout)
            response_path.write_text(json.dumps(parsed_output, ensure_ascii=False, indent=2), encoding="utf-8")
        elif response_path.exists():
            parsed_output = json.loads(response_path.read_text(encoding="utf-8"))
        else:
            parsed_output = json.loads((proc.stdout or "{}").strip() or "{}")
            response_path.write_text(json.dumps(parsed_output, ensure_ascii=False, indent=2), encoding="utf-8")
        return AdapterResult(
            status="success",
            exit_code=0,
            parsed_output=parsed_output,
            error_message=None,
            request_payload_path=request_payload_path,
            response_payload_path=str(response_path),
            started_at=started_at,
            finished_at=finished_at,
            command_line=" ".join(command),
            raw_output_text=proc.stdout or json.dumps(parsed_output, ensure_ascii=False),
        )

    def generate_questions(self, payload: dict) -> AdapterResult:
        return self._run(["agent-generate"], payload, "generate")

    def review_attempt(self, payload: dict) -> AdapterResult:
        return self._run(["agent-review"], payload, "review")

    def _codex_prompt(self, kind: str, payload: dict) -> str:
        if kind == "generate":
            schema = '{"items":[{"stem":"...","reference_answer":"...","scoring_rubric":"...","question_type":"short_answer","difficulty":"medium"}]}'
        else:
            schema = '{"score":88,"mistake_reason":"...","suggestion":"...","summary":"..."}'
        return (
            "Return exactly one JSON object and no markdown.\n"
            f"Required shape: {schema}\n"
            f"Request JSON: {json.dumps(payload, ensure_ascii=False)}"
        )

    def _parse_codex_json(self, stdout: str) -> dict:
        for line in reversed(stdout.splitlines()):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") == "item.completed":
                item = event.get("item") or {}
                if item.get("type") == "agent_message":
                    return json.loads(item.get("text") or "{}")
        return json.loads(stdout.strip() or "{}")
