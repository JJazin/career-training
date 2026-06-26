# Backend MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single-user, local-first backend that runs the full `课程 -> 章节/知识点 -> 题目草稿 -> 发布 -> 作答 -> AI 讲评 -> 复习 -> 证据 -> dashboard` loop over HTTP with SQLite and local file storage.

**Architecture:** Use Python stdlib only: `wsgiref` for HTTP, `sqlite3` for persistence, `unittest` for TDD, and local JSON/Markdown files for raw AI payloads and imports. Keep one small backend package with explicit route handlers, one database module, one agent adapter module, and thin domain services to avoid framework setup and dependency churn.

**Tech Stack:** Python 3.12 stdlib, SQLite, WSGI, `unittest`

---

## File Map

- Create: `backend_mvp/__init__.py`
- Create: `backend_mvp/config.py`
- Create: `backend_mvp/db.py`
- Create: `backend_mvp/file_store.py`
- Create: `backend_mvp/agent_adapter.py`
- Create: `backend_mvp/services.py`
- Create: `backend_mvp/app.py`
- Create: `backend_mvp/server.py`
- Create: `tests/test_http_api.py`
- Create: `scripts/smoke_backend_mvp.py`
- Create: `README.md`

### Task 1: Scaffold the app and prove the first vertical slice

**Files:**
- Create: `backend_mvp/__init__.py`
- Create: `backend_mvp/config.py`
- Create: `backend_mvp/db.py`
- Create: `backend_mvp/app.py`
- Create: `backend_mvp/server.py`
- Test: `tests/test_http_api.py`

- [ ] **Step 1: Write the failing health-check test**

```python
def test_health_returns_runtime_checks(self):
    response = self.client.get("/health")
    self.assertEqual(response["status"], 200)
    self.assertTrue(response["json"]["success"])
    self.assertEqual(response["json"]["data"]["status"], "ok")
```

- [ ] **Step 2: Run the test to verify RED**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_health_returns_runtime_checks -v`
Expected: `ImportError` or `AttributeError` because app/server code does not exist yet.

- [ ] **Step 3: Write the minimum server, config, and response wrapper**

```python
def ok(data):
    return {"success": True, "data": data, "error": None}
```

- [ ] **Step 4: Run the test to verify GREEN**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_health_returns_runtime_checks -v`
Expected: `ok`

- [ ] **Step 5: Add SQLite bootstrap and schema initialization test-first**

```python
def test_create_course_then_list_courses(self):
    created = self.client.post("/courses", {"name": "计算机基础"})
    listed = self.client.get("/courses")
    self.assertEqual(len(listed["json"]["data"]["items"]), 1)
```

- [ ] **Step 6: Implement schema bootstrap for all MVP tables and course list/create**

Required tables: `courses`, `modules`, `knowledge_points`, `questions`, `question_versions`, `question_knowledge_points`, `attempts`, `ai_reviews`, `review_tasks`, `training_records`, `evidence_items`, `jobs`, `agent_invocations`, `app_settings`

- [ ] **Step 7: Re-run focused tests**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_health_returns_runtime_checks tests.test_http_api.BackendApiTest.test_create_course_then_list_courses -v`
Expected: both pass.

### Task 2: Build course tree and markdown import flows

**Files:**
- Modify: `backend_mvp/db.py`
- Modify: `backend_mvp/file_store.py`
- Modify: `backend_mvp/services.py`
- Modify: `backend_mvp/app.py`
- Test: `tests/test_http_api.py`

- [ ] **Step 1: Write the failing tree test**

```python
def test_course_detail_returns_modules_and_knowledge_points(self):
    course = self.client.post("/courses", {"name": "网络协议"})
    module = self.client.post(f"/courses/{course_id}/modules", {"title": "TCP"})
    self.client.post(f"/modules/{module_id}/knowledge-points", {"title": "三次握手"})
    detail = self.client.get(f"/courses/{course_id}")
    self.assertEqual(detail["json"]["data"]["modules"][0]["knowledge_points"][0]["title"], "三次握手")
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_course_detail_returns_modules_and_knowledge_points -v`
Expected: 404 or empty modules.

- [ ] **Step 3: Implement module / knowledge-point create + patch + detail tree**

Use SQLite joins and a small assembler in `services.py`. Keep the tree builder local; no extra abstraction.

- [ ] **Step 4: Write the failing markdown import test**

```python
def test_import_markdown_creates_draft_structure_without_partial_writes(self):
    imported = self.client.post(
        f"/courses/{course_id}/import",
        {"source_path": self.sample_markdown_path},
    )
    detail = self.client.get(f"/courses/{course_id}")
    self.assertGreaterEqual(len(detail["json"]["data"]["modules"]), 1)
```

- [ ] **Step 5: Verify RED**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_import_markdown_creates_draft_structure_without_partial_writes -v`
Expected: import endpoint missing or no modules created.

- [ ] **Step 6: Implement import job logging, file copy, markdown parsing, and transactional writes**

Use heading lines for modules and bullet lines for knowledge points. Save the import source copy under the data directory. On failure, roll back the inserts and write a failed `jobs` row with error details.

- [ ] **Step 7: Re-run Task 2 tests**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_course_detail_returns_modules_and_knowledge_points tests.test_http_api.BackendApiTest.test_import_markdown_creates_draft_structure_without_partial_writes -v`
Expected: both pass.

### Task 3: Build question generation, publish, attempts, and AI review

**Files:**
- Create: `backend_mvp/agent_adapter.py`
- Modify: `backend_mvp/file_store.py`
- Modify: `backend_mvp/services.py`
- Modify: `backend_mvp/app.py`
- Test: `tests/test_http_api.py`

- [ ] **Step 1: Write the failing question draft test**

```python
def test_generate_questions_creates_drafts_and_raw_output(self):
    generated = self.client.post(
        f"/courses/{course_id}/generate-questions",
        {"module_id": module_id, "question_type": "short_answer", "count": 2},
    )
    self.assertEqual(len(generated["json"]["data"]["items"]), 2)
    self.assertTrue(generated["json"]["data"]["items"][0]["raw_output_path"])
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_generate_questions_creates_drafts_and_raw_output -v`
Expected: 404.

- [ ] **Step 3: Implement fake agent adapter + generation flow**

The adapter must:
- accept structured input
- log `jobs` and `agent_invocations`
- save prompt and response payload files
- return normalized JSON for question generation and review

- [ ] **Step 4: Add publish/edit tests first**

```python
def test_edit_then_publish_question_freezes_published_version(self):
    updated = self.client.patch(f"/questions/{question_id}", {"stem": "编辑后的题目"})
    published = self.client.post(f"/questions/{question_id}/publish", {})
    fetched = self.client.get(f"/questions/{question_id}")
    self.assertEqual(fetched["json"]["data"]["status"], "published")
```

- [ ] **Step 5: Add attempt + failed review test first**

```python
def test_failed_review_keeps_attempt_queryable(self):
    attempt = self.client.post(f"/questions/{question_id}/attempts", {"answer_text": "..."})
    review = self.client.post(f"/attempts/{attempt_id}/review", {"simulate_failure": True})
    fetched = self.client.get(f"/attempts/{attempt_id}")
    self.assertFalse(review["json"]["success"])
    self.assertEqual(fetched["json"]["data"]["id"], attempt_id)
```

- [ ] **Step 6: Add successful review test first**

```python
def test_successful_review_creates_review_task_and_training_record(self):
    review = self.client.post(f"/attempts/{attempt_id}/review", {})
    records = self.client.get("/records")
    today = self.client.get("/review/today")
    self.assertEqual(review["json"]["data"]["status"], "success")
    self.assertGreaterEqual(len(records["json"]["data"]["items"]), 1)
    self.assertGreaterEqual(len(today["json"]["data"]["items"]), 1)
```

- [ ] **Step 7: Implement minimal code to satisfy the three behaviors**

Rules to keep:
- attempts are append-only
- review failure never deletes attempts
- successful review creates `ai_reviews`, `training_records`, and `review_tasks`
- raw output and parsed output both persist

- [ ] **Step 8: Re-run focused tests**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_generate_questions_creates_drafts_and_raw_output tests.test_http_api.BackendApiTest.test_edit_then_publish_question_freezes_published_version tests.test_http_api.BackendApiTest.test_failed_review_keeps_attempt_queryable tests.test_http_api.BackendApiTest.test_successful_review_creates_review_task_and_training_record -v`
Expected: all pass.

### Task 4: Build review completion, evidence, records, dashboard, smoke flow, and docs

**Files:**
- Modify: `backend_mvp/services.py`
- Modify: `backend_mvp/app.py`
- Create: `scripts/smoke_backend_mvp.py`
- Create: `README.md`
- Test: `tests/test_http_api.py`

- [ ] **Step 1: Write the failing review completion test**

```python
def test_complete_review_updates_status_and_mastery(self):
    completed = self.client.post(f"/review/{task_id}/complete", {"score": 88})
    today = self.client.get("/review/today")
    self.assertEqual(completed["json"]["data"]["status"], "completed")
```

- [ ] **Step 2: Write the failing evidence + dashboard tests**

```python
def test_records_and_dashboard_are_renderable(self):
    evidence = self.client.post("/evidence", {"training_record_id": record_id, "note": "可作为证据"})
    dashboard = self.client.get("/dashboard")
    self.assertTrue(evidence["json"]["success"])
    self.assertIn("today_training", dashboard["json"]["data"])
```

- [ ] **Step 3: Verify RED**

Run: `python3 -m unittest tests.test_http_api.BackendApiTest.test_complete_review_updates_status_and_mastery tests.test_http_api.BackendApiTest.test_records_and_dashboard_are_renderable -v`
Expected: 404 or missing keys.

- [ ] **Step 4: Implement review completion, evidence write, records query, dashboard query**

Keep analytics read-only. Use explainable priority rules for review ordering: low score first, recent mistakes next, overdue next, manual first if flagged.

- [ ] **Step 5: Add smoke script using the real HTTP server**

Run through:
1. `/health`
2. create 3 courses
3. add module + knowledge points
4. import markdown
5. generate 2 draft questions
6. edit + publish 1 question
7. submit 1 attempt
8. simulate failed review
9. run successful review
10. fetch review today
11. complete one review
12. mark evidence
13. fetch dashboard

- [ ] **Step 6: Document run/test/smoke commands**

Document `python3 -m backend_mvp.server`, `python3 -m unittest -v`, and `python3 scripts/smoke_backend_mvp.py`.

- [ ] **Step 7: Run the full suite**

Run: `python3 -m unittest -v`
Expected: all tests pass.

- [ ] **Step 8: Run the smoke script**

Run: `python3 scripts/smoke_backend_mvp.py`
Expected: exits 0 after the 13-step flow.
