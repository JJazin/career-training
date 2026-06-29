# 后端 MVP Coding Agent Prompt

你是后端 coding agent。请在本地仓库工作：

`<repo-root>`

统一开发分支：

`feature/mvp-implementation`

前端和后端必须共用这个分支提交代码。后端开发不要等待前端完成；按接口契约实现 HTTP API，并提供可独立运行的冒烟用例。前端可以用同形 mock 并行开发。

## 必读文档

先完整阅读：

- `prd/plan/career-training-prd.md`
- `prd/plan/career-training-backend-design.md`
- `prd/plan/career-training-database-design.md`
- `prd/plan/career-training-test-plan.md`
- `prd/career-training-roadmap.md`
- `prd/plan/frontend-mvp-agent-prompt.md`

## 工作模式

使用 ponytail + TDD。

- ponytail：单体优先、SQLite 优先、本地文件优先。不要做多用户、权限、Docker、分布式任务队列、复杂推荐算法、在线协作。不要为了未来扩展创建空抽象。
- TDD：按垂直切片推进。一个接口行为测试 -> 最少实现 -> 通过 -> 小步重构 -> 下一个行为。测试通过 HTTP 接口或服务公共接口验证行为，不测试私有函数。

## 并行开发边界

后端负责：

- HTTP API。
- SQLite schema、迁移或自动初始化。
- 业务规则和数据一致性。
- Agent CLI 统一适配层。
- 本地文件存储。
- 后端冒烟用例。

后端不要实现：

- 前端页面。
- UI 状态。
- 登录、权限、多用户。
- 复杂异步任务队列。

前后端通过接口契约集成。后端字段变化必须保持前端可渲染数据稳定。

## 技术栈选择

仓库当前可能只有文档，没有工程骨架。请选择最小可运行方案：

- 优先 Node.js + TypeScript + SQLite，或 Python + FastAPI + SQLite。
- 选择标准：依赖少、启动快、测试方便、本地部署简单。
- 不使用 Docker。
- 不引入 PostgreSQL、Redis、消息队列。

## 统一返回结构

成功：

```json
{
  "success": true,
  "data": {},
  "error": null
}
```

失败：

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "课程名不能为空",
    "detail": "name is required"
  }
}
```

所有错误必须给出可操作原因，不能只返回 unknown error。

## MVP 数据表

实现这些 SQLite 表：

- `courses`
- `modules`
- `knowledge_points`
- `questions`
- `question_versions`
- `question_knowledge_points`
- `attempts`
- `ai_reviews`
- `review_tasks`
- `training_records`
- `evidence_items`
- `jobs`
- `agent_invocations`
- `app_settings`

规则：

- 历史数据不可覆盖。
- 题目草稿和正式题目分开。
- 作答和讲评分版本保存。
- AI 原始输出和解析结果都要保留。
- 课程、题目优先归档，不做物理删除。
- 大文本和原始输出可以落本地文件，数据库保存路径和摘要。

## MVP 后端模块

### 1. 启动与配置

能力：

- 本地服务启动。
- 健康检查接口。
- 数据目录可写检查。
- SQLite 文件可创建检查。
- Agent CLI 可执行检查。
- 至少一个 AI Provider 可配置。

建议接口：

- `GET /health`

### 2. 课程与内容模型

接口：

- `POST /courses`
- `GET /courses`
- `GET /courses/{id}`
- `POST /courses/{id}/archive`
- `POST /courses/{id}/modules`
- `PATCH /modules/{id}`
- `POST /modules/{id}/knowledge-points`
- `PATCH /knowledge-points/{id}`

规则：

- 课程是最高层对象。
- 章节属于课程。
- 知识点属于章节。
- 章节结构变化不能破坏历史作答。

### 3. 课程导入

接口：

- `POST /courses/{id}/import`

MVP 只做：

- 手动创建课程。
- 记录课程 URL。
- 导入本地 Markdown。
- Markdown 解析生成章节和知识点草稿。

不做：

- 自动抓取课程全文。
- 复杂章节识别算法。

失败规则：

- 导入失败不能污染正式课程数据。
- 保留失败原因。
- 保留可重试上下文。

### 4. 题目生成

接口：

- `POST /courses/{id}/generate-questions`
- `GET /questions/{id}`
- `PATCH /questions/{id}`
- `POST /questions/{id}/publish`

规则：

- 生成结果先进入草稿态。
- 草稿可编辑、删除、重生成。
- 确认后才发布为正式题目。
- 每道题必须关联课程、章节、至少一个知识点。
- 保留 prompt、provider、raw output、解析结果。
- 生成失败保留已生成草稿。

MVP 题型：

- 简答题
- 场景分析题
- 面试向题

### 5. Agent CLI 适配

模块：`agent-adapter`

职责：

- 统一 Kimi / Claude Codex / CodeWhale CLI 调用方式。
- 业务层只传结构化输入，不直接拼 CLI 命令。
- 输出统一内部 JSON。
- 记录调用日志。

必须记录：

- provider
- cli_name
- command_line
- request_payload_path
- response_payload_path
- exit_code
- status
- error_message
- started_at
- finished_at

测试中允许使用 fake adapter，返回固定题目和讲评 JSON。

### 6. 作答与讲评

接口：

- `POST /questions/{id}/attempts`
- `POST /attempts/{id}/review`
- `GET /attempts/{id}`

规则：

- 作答先保存，再讲评。
- 讲评失败不影响作答落库。
- 作答可多版本保存。
- AI 讲评结果可人工修订，但原始输出必须保留。
- 讲评成功后生成训练记录。
- 讲评成功后生成复习任务。

### 7. 复习

接口：

- `GET /review/today`
- `POST /review/{id}/complete`

MVP 规则：

- 低分题优先。
- 最近错题优先。
- 到期复习优先。
- 用户手动标记优先。
- 高分题延后复习。

要求：

- 每条复习任务必须有 `reason`。
- 完成后更新下一次复习时间。
- 完成后更新知识点掌握度。
- 不做复杂间隔复习算法。

### 8. 训练记录与证据

接口：

- `GET /records`
- `POST /evidence`

规则：

- 训练记录汇总作答、讲评、课程、章节、知识点。
- 证据必须引用 `training_record_id`。
- 证据不复制和改写原始作答/讲评。
- 支持导出 Markdown。

### 9. 首页汇总

接口：

- `GET /dashboard`

返回最小可渲染数据：

- 今日训练
- 今日复习
- 薄弱知识点
- 最近 AI 讲评
- 本周趋势
- 课程进度

`analytics` 只读，不写业务数据。

## 后端 TDD 垂直切片

按下面顺序做，每次一个行为：

1. 服务启动，`GET /health` 返回 OK。
2. SQLite 初始化成功，创建课程后可查询。
3. 新增章节和知识点后，课程详情可返回章节树。
4. Markdown 导入可生成章节和知识点草稿。
5. 题目生成可创建草稿，并保存 raw output。
6. 编辑草稿题目后发布为正式题。
7. 提交作答后生成不可覆盖的 attempt。
8. Agent 讲评失败时 attempt 仍可查询。
9. Agent 讲评成功后保存 ai_review、training_record、review_task。
10. 今日复习返回 reason 和 priority。
11. 完成复习后更新 review_task 和 mastery_level。
12. 标记证据后可从 records 追溯到原始作答和讲评。
13. dashboard 返回首页最小可渲染数据。

## 后端冒烟用例

实现并能手动/自动跑通：

1. 启动服务，调用 `GET /health`。
2. 创建 3 门课程：计算机基础、网络协议、支付业务。
3. 给网络协议新增 1 个章节、2 个知识点。
4. 导入一份本地 Markdown，生成章节/知识点草稿。
5. 调用生成题目接口，得到 2 道草稿题，确认 raw output 已保存。
6. 编辑 1 道草稿题并发布。
7. 对发布题提交一次 Markdown 作答。
8. 模拟 Agent 失败，确认作答仍可查询。
9. 模拟 Agent 成功，确认讲评、训练记录、复习任务生成。
10. 查询今日复习，确认每条任务有原因。
11. 完成一次复习，确认状态和掌握度更新。
12. 标记一条训练记录为证据。
13. 查询 dashboard，确认今日训练、今日复习、薄弱点、最近讲评可渲染。

## 可提测完成标准

后端达到可提测时必须满足：

- 所有 MVP 接口可用。
- SQLite schema 可自动初始化或有清晰迁移命令。
- 主链路跑通：课程 -> 章节/知识点 -> 题目草稿 -> 发布 -> 作答 -> AI 讲评 -> 复习任务 -> 证据。
- Agent 调用失败不导致数据丢失。
- 生成类接口保留 prompt、raw output、解析结果。
- 所有关键资源可追溯到 `course_id`。
- 历史作答和讲评不可被覆盖。
- 后端测试通过。
- 后端冒烟用例通过。
- 服务启动命令、测试命令、数据目录配置写入 README 或项目文档。
- 代码已提交到 `feature/mvp-implementation`。

## 禁止事项

- 不做登录、多用户、权限。
- 不做 Docker。
- 不做分布式任务队列。
- 不做复杂复习算法。
- 不做自动抓取全部课程全文。
- 不让业务层直接拼 Agent CLI 命令。
- 不用更新接口覆盖历史事实数据。
