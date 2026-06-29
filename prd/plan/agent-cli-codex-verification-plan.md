# Agent CLI Codex Verification Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify the backend `RealAgentAdapter` can drive the local `codex` CLI end-to-end with real request/response payload files, provider propagation, and parsed JSON output.

**Architecture:** Keep the verification thin. Use the existing backend adapter seam and a tiny temporary shim script only when needed to isolate CLI contract issues. First validate the direct `codex` entrypoint on this machine, then validate backend integration against `RealAgentAdapter`, then validate one real smoke path through the HTTP API with `CAREER_TRAINING_AGENT_PROVIDER` set.

**Tech Stack:** Python 3, local `codex` CLI, unittest, existing `backend.agent_adapter.RealAgentAdapter`, existing `tests/test_http_api.py`.

---

### Task 1: Confirm the local Codex CLI contract

**Files:**
- Modify: none
- Test: terminal commands only

- [x] **Step 1: Check the CLI is present**

Run:

```bash
which codex
codex --help
```

Expected:

- `which codex` prints a real path.
- `codex --help` shows the `exec` subcommand and exits 0.

- [x] **Step 2: Capture the execution shape**

Run:

```bash
codex exec --help
```

Expected:

- Help output confirms non-interactive execution mode exists.
- Note the argument style for the working verification command.

### Task 2: Verify `RealAgentAdapter` against a real `codex`-style shim

**Files:**
- Modify: `tests/test_http_api.py`
- Test: `python3 -m unittest tests.test_http_api.BackendApiTest.test_real_adapter_executes_cli_and_passes_provider -v`

- [x] **Step 1: Write the failing test**

Add one test that:

- creates a temporary executable shim,
- invokes `RealAgentAdapter` with that shim as `agent_cli`,
- asserts the adapter writes request and response payload files,
- asserts `CAREER_TRAINING_AGENT_PROVIDER` reaches the child process,
- asserts parsed JSON is returned for both generate and review flows.

Minimal check shape:

```python
adapter = RealAgentAdapter(FileStore(self.data_dir), str(script), "kimi")
generated = adapter.generate_questions({"module_title": "TCP"})
reviewed = adapter.review_attempt({"answer_text": "答案"})

assert generated.status == "success"
assert reviewed.status == "success"
assert "kimi" in generated.parsed_output["items"][0]["stem"]
assert reviewed.parsed_output["mistake_reason"] == "kimi"
```

- [x] **Step 2: Run it to verify it fails if the contract is broken**

Run:

```bash
python3 -m unittest tests.test_http_api.BackendApiTest.test_real_adapter_executes_cli_and_passes_provider -v
```

Expected:

- Fails until the adapter or shim contract is correct.

- [x] **Step 3: Keep the adapter contract minimal**

Do not add a new adapter abstraction. Use the existing `RealAgentAdapter._run()` contract:

- `agent_cli` command,
- `agent-generate` / `agent-review`,
- request payload path,
- response payload path,
- `CAREER_TRAINING_AGENT_PROVIDER`.

- [x] **Step 4: Re-run the test to verify it passes**

Run:

```bash
python3 -m unittest tests.test_http_api.BackendApiTest.test_real_adapter_executes_cli_and_passes_provider -v
```

Expected:

- PASS.

### Task 3: Verify the HTTP API can surface a real Codex-backed run

**Files:**
- Modify: `tests/test_http_api.py`
- Test: `python3 -m unittest discover -s tests -v`

- [x] **Step 1: Add one end-to-end API test**

Add one test that patches `RealAgentAdapter._run` or uses a local shim to confirm:

- the app creates the correct adapter for a provider,
- `/courses/{id}/generate-questions` returns usable draft items,
- `/attempts/{id}/review` returns a parsed review body,
- provider switching still works per request.

Minimal check shape:

```python
reviewed = client.post(f"/attempts/{attempt['id']}/review", {"provider": "codewhale"})
assert reviewed["status"] == 200
```

- [x] **Step 2: Run the suite**

Run:

```bash
python3 -m unittest discover -s tests -v
```

Expected:

- All backend tests pass.
- The new real-adapter coverage is included.

### Task 4: Run a real Codex CLI smoke from the repo root

**Files:**
- Modify: none
- Test: temporary shell script only

- [x] **Step 1: Create a one-shot smoke command**

Run a temporary command that:

- starts the backend with `CAREER_TRAINING_AGENT_CLI=codex`,
- points `CAREER_TRAINING_AGENT_PROVIDER=claude-codex`,
- exercises one generate and one review call,
- confirms request/response payload files exist and parse.

Expected:

- The command exits 0.
- The response JSON is valid.

- [x] **Step 2: Capture the exact failure if Codex CLI cannot run non-interactively**

If the command fails, record:

- full `command_line`,
- exit code,
- stderr/stdout,
- whether the failure is CLI auth, sandbox, prompt format, or payload contract.

### Task 5: Close the loop in the QA report

**Files:**
- Modify: `prd/plan/browser-ui-qa-report.md`
- Modify: `prd/plan/agent-cli-codex-verification-plan.md` if the smoke result changes assumptions

- [x] **Step 1: Update the remaining risk section**

State clearly whether `claude-codex` is:

- verified end-to-end,
- verified only through the shim,
- or still unverified.

- [x] **Step 2: Save the evidence**

Record:

- command used,
- result,
- paths to generated payload files,
- provider string observed by the child process.

## Self-Review

Coverage check:

- CLI presence: Task 1
- adapter contract: Task 2
- HTTP integration: Task 3
- real Codex smoke: Task 4
- report update: Task 5

Placeholder scan:

- no `TBD`
- no `TODO`
- no missing file paths

Type consistency:

- `RealAgentAdapter`
- `CAREER_TRAINING_AGENT_PROVIDER`
- `agent-generate`
- `agent-review`

Plan complete. Execute Task 1 first, then Task 2, then Task 3. Task 4 is only needed if you want a true local Codex smoke beyond the shim.

## Execution Result - 2026-06-29

Conclusion: PASS for local Codex CLI, shim adapter contract, HTTP provider routing, and true local Codex-backed HTTP smoke.

Evidence:

- `which codex`: 本机 `PATH` 中的 `codex`
- `codex --help`: exits 0 and lists `exec`
- `codex exec --help`: exits 0 and confirms `codex exec [OPTIONS] [PROMPT]`, `--json`, and `--cd`
- Shim adapter test: `python3 -m unittest tests.test_http_api.BackendApiTest.test_real_adapter_executes_cli_and_passes_provider -v` passed
- Codex JSONL parser test: `python3 -m unittest tests.test_http_api.BackendApiTest.test_real_adapter_parses_codex_exec_jsonl -v` passed
- HTTP provider routing test: covered by `tests.test_http_api.BackendApiTest.test_request_provider_selects_adapter_per_call`
- Agent failure handling test: covered by `tests.test_http_api.BackendApiTest.test_generate_questions_reports_agent_failure`
- Real Codex HTTP smoke: temporary Python client with `create_app(AppConfig(agent_cli="codex", default_provider="claude-codex"))` returned 200 for both generate and review

Real Codex HTTP smoke payload evidence:

- Temp dir: 本机临时目录
- Generate request: 临时数据目录中的 `agent_requests/*.json`
- Generate response: 临时数据目录中的 `agent_requests/*.response.json`
- Review request: 临时数据目录中的 `agent_requests/*.json`
- Review response: 临时数据目录中的 `agent_requests/*.response.json`
- Payload parse check: `PAYLOAD_FILES_PARSE ok`

Notes:

- Sandboxed Python subprocess probes can fail with `Operation not permitted` from Codex app-server initialization. The non-sandboxed smoke is the authoritative local result for this CLI path.
- The smoke exposed a backend failure-path bug where `/generate-questions` returned 500 when the adapter failed before producing parsed output. This is now covered by a regression test and returns `422 AI_CALL_FAILED`.
