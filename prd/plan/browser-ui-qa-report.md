# 浏览器级 UI QA 报告

## 结论

PASS（真实后端 + fake Agent provider；真实 Codex CLI 路径已通过 HTTP smoke）

本轮已重新启动真实后端和真实前端，用 Playwright Chromium 完成浏览器级复测。HTTP/CORS 响应头、真实 API 数据形状、课程库行级操作、题目生成、练习讲评、复习页、训练记录和移动端首页均已验证通过。浏览器主流程使用顶部 Provider 切换到 `fake` 后验证；`RealAgentAdapter + codex exec --json` 已另做本机 HTTP smoke，generate/review 均返回 200 并写入可解析请求/响应文件。

## 环境

- 分支：`feature/mvp-implementation`
- 前端 URL：`http://127.0.0.1:5174`
- 后端 URL：`http://127.0.0.1:8765`
- 浏览器工具：Playwright Chromium
- 桌面视口：`1440x900`
- 移动视口：`390x844`

## 验证命令

- 后端启动命令：

```bash
python3 -m backend.server
```

本次复测后端启动命令：

```bash
CAREER_TRAINING_PROVIDER=fake python3 -m backend.server
```

- 前端 mock 模式启动命令：

```bash
cd frontend && npm run dev
```

- 前端真实后端模式启动命令：

```bash
cd frontend && VITE_USE_REAL_API=1 VITE_API_BASE=http://127.0.0.1:8765 npm run dev
```

- QA 运行命令：

```bash
npx tsx frontend/qa/ui-qa.ts
```

- 本次修复后验证命令：

```bash
python3 -m unittest discover -s tests -v
cd frontend && npm test -- --run
cd frontend && npm run build
```

## 主流程结果

| 步骤 | 结果 | 备注 |
| --- | --- | --- |
| 首页加载 | PASS | 真实后端 + fake provider 下 dashboard 可见 |
| 进入课程库 | PASS |  |
| 新建课程 | PASS |  |
| 编辑课程名 | PASS | 当前已提供编辑入口 |
| 归档课程二次确认 | PASS | 当前已提供归档确认 |
| 进入课程详情 | PASS |  |
| 新增章节 | PASS | 已改为页面内输入 |
| 新增知识点 | PASS | 已改为页面内输入 |
| 修改章节备注 | PASS |  |
| 打开题目生成面板 | PASS |  |
| 生成 2 道草稿题 | PASS |  |
| 编辑草稿题 | PASS |  |
| 确认入库 | PASS |  |
| 提交 Markdown 答案 | PASS |  |
| 讲评成功展示分数/错因/建议 | PASS |  |
| 进入复习页 | PASS |  |
| 复习原因可见 | PASS |  |
| 完成复习 | PASS |  |
| 跳过复习并填写原因 | PASS | 已改为页面内输入 |
| 进入训练记录 | PASS |  |
| 标记证据 | PASS |  |
| 导出 Markdown | PASS |  |
| Provider 切换 | PASS | 顶部 select 可切到 `fake`，文案同步更新；真实 API 请求带 `X-Agent-Provider` |

## 页面检查

| 页面 | 桌面 | 移动 | Console | 备注 |
| --- | --- | --- | --- | --- |
| 首页 | PASS | PASS | PASS | 真实后端 + fake provider |
| 课程库 | PASS | PASS | PASS | 真实后端 + fake provider |
| 课程详情 | PASS | 未单独移动截图 | PASS | 真实后端 + fake provider |
| 题目生成面板 | PASS | 未单独移动截图 | PASS | 真实后端 + fake provider |
| 练习页 | PASS | 未单独移动截图 | PASS | 真实后端 + fake provider |
| 复习页 | PASS | 未单独移动截图 | PASS | 真实后端 + fake provider |
| 训练记录 | PASS | 未单独移动截图 | PASS | 真实后端 + fake provider |

## Console 记录

### Errors

无。

### Warnings

无。

## 问题清单

### P1 - 真实后端 `Content-Length: 0` 与响应体不一致

- 现象：
  - 真实后端模式下，浏览器 fetch `GET /dashboard` 曾返回 HTTP 200，但 `response.text()` 为空。
  - 抓包可见响应体存在，但响应头曾出现 `Content-Length: 0`。
- 影响：
  - 真实后端联调阻断。
- 修复：
  - `backend/server.py` 已改为自管 HTTP 响应头，统一写入正确 `Content-Length`。
  - `OPTIONS` 预检返回 CORS 头和 `Content-Length: 0`。
- 当前状态：
  - 已修复，并通过真实浏览器复测。
- 建议修复位置：
  - 已处理：`backend/server.py`。

### P2 - 前端真实 API GET 请求携带 `Content-Type: application/json`

- 现象：
  - 早期实现对所有请求设置 `Content-Type`，包括 GET。
- 影响：
  - 增加与 WSGI 后端的兼容风险。
- 修复：
  - `frontend/src/api/realAdapter.ts` 已改为只给非 GET 请求设置 `Content-Type`。
- 当前状态：
  - 已修复。
- 建议修复位置：
  - 已处理：`frontend/src/api/realAdapter.ts`。

### P3 - 部分表单交互使用浏览器 `prompt`

- 现象：
  - 新增章节、新增知识点、跳过复习原因曾使用 `window.prompt`。
- 影响：
  - 浏览器自动化复杂，用户体验弱。
- 修复：
  - `frontend/src/pages/courseDetail.ts` 已将新增章节和新增知识点改为页面内输入。
  - `frontend/src/pages/review.ts` 已将跳过原因改为页面内输入。
- 当前状态：
  - 主流程高频 `prompt` 已修复。
  - 课程库编辑/导入仍保留低频 `prompt`，不阻塞主流程。
- 建议修复位置：
  - 已处理：`frontend/src/pages/courseDetail.ts`、`frontend/src/pages/review.ts`。

### P4 - 课程库缺少编辑/归档入口

- 现象：
  - 早期课程库缺少清晰的编辑/归档操作入口，且行级操作曾有选中对象风险。
- 影响：
  - QA 主流程无法覆盖课程编辑和归档确认。
- 修复：
  - `frontend/src/pages/courses.ts` 已为每行增加“编辑 / 归档 / 导入”按钮。
  - 行级操作直接绑定当前行课程，按钮点击不会冒泡进入课程详情。
  - 顶部“导入课程”也已修正为使用当前 active 列表。
- 当前状态：
  - 已修复。
- 建议修复位置：
  - 已处理：`frontend/src/pages/courses.ts`。

## 修复后验证

| 验证项 | 结果 |
| --- | --- |
| 后端单测 `python3 -m unittest discover -s tests -v` | PASS，18 tests |
| 前端测试 `npm test -- --run` | PASS，14 tests |
| 前端构建 `npm run build` | PASS |
| Playwright 真实后端 smoke | PASS，截图保存在本机临时目录 |
| Codex CLI HTTP smoke | PASS，`RealAgentAdapter` 调用 `codex exec --json` 完成 generate/review |

## Codex CLI 证据

- CLI 路径：本机 `PATH` 中的 `codex`
- 非交互入口：`codex exec [OPTIONS] [PROMPT]`，支持 `--json` 与 `--cd`
- HTTP smoke 命令：临时 Python client 创建 `create_app(AppConfig(agent_cli="codex", default_provider="claude-codex"))`，依次调用 `/courses/{id}/generate-questions` 与 `/attempts/{id}/review`
- Generate 结果：`HTTP_GENERATE_STATUS 200`，adapter status `success`
- Generate request：临时数据目录中的 `agent_requests/*.json`
- Generate response：临时数据目录中的 `agent_requests/*.response.json`
- Review 结果：`HTTP_REVIEW_STATUS 200`，adapter status `success`，score `88`
- Review request：临时数据目录中的 `agent_requests/*.json`
- Review response：临时数据目录中的 `agent_requests/*.response.json`
- Payload 文件：`PAYLOAD_FILES_PARSE ok`
- Provider 传播：shim 单测确认 `CAREER_TRAINING_AGENT_PROVIDER=kimi` 可到达子进程；HTTP smoke 使用 `provider=claude-codex` 构造 adapter。

## 截图证据

历史截图目录：

- `frontend/qa/screenshots/home-desktop.png`
- `frontend/qa/screenshots/courses-desktop.png`
- `frontend/qa/screenshots/course-detail-desktop.png`
- `frontend/qa/screenshots/generate-panel.png`
- `frontend/qa/screenshots/practice-review-success.png`
- `frontend/qa/screenshots/review.png`
- `frontend/qa/screenshots/records.png`
- `frontend/qa/screenshots/home-mobile.png`
- `frontend/qa/screenshots/practice-mobile.png`

本次复测截图保存在本机临时目录，未纳入仓库提交。

## 未覆盖风险

- 真实 Agent CLI 调用未在浏览器主流程中覆盖；已由后端 HTTP smoke 覆盖 `RealAgentAdapter + codex` 路径。
- Markdown 文件导入未在浏览器主流程中覆盖。
- 多章节、多知识点复杂数据未覆盖。
- 主流程浏览器复测使用 `fake` provider；`claude-codex` 的 Codex CLI 路径已本机 smoke，`kimi`、`codewhale` 对应外部 CLI 仍未实机验证。

## 复测建议

1. 用真实后端模式重跑首页和课程库：

```bash
python3 -m backend.server
cd frontend && VITE_USE_REAL_API=1 VITE_API_BASE=http://127.0.0.1:8765 npm run dev
```

2. 确认浏览器中以下接口都能解析 JSON：

- `GET /dashboard`
- `GET /courses`
- `GET /courses/{id}`

3. 重跑 Playwright QA：

```bash
npx tsx frontend/qa/ui-qa.ts
```

4. 若真实 Agent CLI 不可用，QA 时将 Provider 切到 `fake`，或以后端 `CAREER_TRAINING_PROVIDER=fake` 启动。
