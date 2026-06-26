# 职业训练台 数据库设计

> 版本：v0.1  
> 数据库：SQLite  
> 场景：单用户、本地优先、长期训练闭环

---

## 1. 设计目标

- 保存课程、章节、知识点、题目、作答、讲评、复习、证据
- 保留所有历史版本，不覆盖旧数据
- 支持题目草稿和正式题目的区分
- 支持 AI 原始输出和解析结果同时保存
- 支持首页、课程页、练习页、复习页、记录页快速查询

## 2. 设计原则

- 单机优先，结构尽量简单
- 历史数据不可变，新增版本代替覆盖
- 大文本和原始文件落本地文件系统，数据库只存索引与摘要
- 一个业务实体一个主表，必要时用版本表和关联表补充
- 先保证可用和可追溯，再考虑复杂优化

## 3. 为什么选 SQLite

### 3.1 选择原因

- 单用户场景下，SQLite 足够
- 不需要额外部署数据库服务
- 备份简单，文件级复制就可以
- 事务能力足够支撑训练记录和版本保存
- 本地 Mac mini 运行负担小

### 3.2 不选 PostgreSQL 的原因

- 对当前 MVP 来说部署和维护更重
- 需要额外进程、端口和升级管理
- 用户当前目标是先跑通训练闭环，不是做高并发平台

### 3.3 结论

SQLite 作为 MVP 主库最合适，后续如果出现多人协作或复杂查询，再考虑迁移。

---

## 4. 核心实体关系

```mermaid
erDiagram
  courses ||--o{ modules : has
  modules ||--o{ knowledge_points : has
  courses ||--o{ questions : has
  questions ||--o{ question_versions : versions
  questions ||--o{ attempts : answered_by
  attempts ||--o{ ai_reviews : reviewed_by
  questions ||--o{ review_tasks : scheduled_as
  attempts ||--o{ training_records : summarized_as
  training_records ||--o{ evidence_items : supports
  courses ||--o{ jobs : triggers
  jobs ||--o{ agent_invocations : invokes
```

### 关系设计原因

- `courses -> modules -> knowledge_points`：符合用户理解习惯，课程结构清晰
- `questions` 单独成表：题目是训练主对象，后续会被多次作答和讲评
- `question_versions`：防止题目被修改后丢失历史语义
- `attempts`：一次作答就是一个事实记录，不能覆盖
- `ai_reviews`：讲评是一次外部 AI 结果，和作答分开保存
- `review_tasks`：复习任务是调度结果，不等于题目本身
- `training_records`：把一条训练链路的关键内容汇总起来，便于查询和导出
- `jobs` 和 `agent_invocations`：任务与执行日志分离，便于重试和审计

---

## 5. 表设计

### 5.1 `courses`

课程主表。

字段：

- `id`：主键
- `name`：课程名
- `source_type`：来源类型，`manual` / `url` / `markdown`
- `source_url`：来源链接
- `source_path`：本地导入路径
- `status`：`draft` / `active` / `archived`
- `note`：备注
- `created_at`
- `updated_at`

设计原因：

- 课程是最高层对象，所有训练数据都要挂在课程下面
- 状态用 `draft/active/archived`，足够支持 MVP 的使用流
- 来源信息保留，便于回溯课程从哪里来

### 5.2 `modules`

章节表。

字段：

- `id`
- `course_id`
- `title`
- `order_no`
- `status`：`not_started` / `learning` / `mastered` / `reviewing`
- `note`
- `created_at`
- `updated_at`

设计原因：

- 章节属于课程
- 章节状态直接服务首页和课程详情展示
- `order_no` 保持章节树顺序稳定

### 5.3 `knowledge_points`

知识点表。

字段：

- `id`
- `module_id`
- `title`
- `mastery_level`：0-100
- `status`：`not_started` / `learning` / `mastered` / `weak`
- `note`
- `created_at`
- `updated_at`

设计原因：

- 知识点是最小训练单元
- `mastery_level` 让首页和复习页可直接显示薄弱程度
- `status` 便于快速筛选

### 5.4 `questions`

题目逻辑主表。

字段：

- `id`
- `course_id`
- `module_id`
- `status`：`draft` / `published` / `archived`
- `question_type`
- `difficulty`
- `current_version_no`
- `published_version_no`
- `created_by`：`system` / `manual`
- `created_at`
- `updated_at`

设计原因：

- `questions` 只表示“这道题的逻辑身份”
- 题干、答案、评分点放版本表，避免历史覆盖
- `status` 区分草稿和正式题目

### 5.5 `question_versions`

题目版本表。

字段：

- `id`
- `question_id`
- `version_no`
- `stem`
- `reference_answer`
- `scoring_rubric`
- `source_type`：`generated` / `edited` / `manual`
- `raw_generation_text`
- `raw_generation_path`
- `scoring_rubric_json`
- `created_at`

设计原因：

- 题目会被多次修改，必须保留版本
- 原始 AI 输出和人工修改结果分开记录
- `version_no` 便于回放和对比
- 评分标准会随着题目版本变化，单独存 JSON 最适合

### 5.6 `question_knowledge_points`

题目与知识点关联表。

字段：

- `id`
- `question_id`
- `knowledge_point_id`
- `is_primary`

设计原因：

- 一道题可能覆盖多个知识点
- 采用关联表比在题目表里硬塞多个字段更灵活
- `is_primary` 便于列表和统计展示

### 5.7 `attempts`

作答记录表。

字段：

- `id`
- `question_id`
- `question_version_no`
- `answer_text`
- `answer_format`
- `score`
- `submit_status`：`draft` / `submitted` / `reviewed`
- `submit_at`
- `version_no`
- `created_at`
- `updated_at`

设计原因：

- 作答是一次事实发生，不能覆盖
- `question_version_no` 冻结当时题目的上下文
- `version_no` 允许多次作答保留历史

### 5.8 `ai_reviews`

AI 讲评表。

字段：

- `id`
- `attempt_id`
- `provider`
- `prompt_text`
- `prompt_path`
- `raw_output_text`
- `raw_output_path`
- `parsed_output_json`
- `score`
- `mistake_reason`
- `suggestion`
- `status`：`success` / `failed` / `manual_fixed`
- `created_at`

设计原因：

- 讲评属于 AI 调用结果，和作答分开
- 原始输出必须保留，方便排查和重放
- 解析结果单独存，便于前端直接渲染

### 5.9 `review_tasks`

复习任务表。

字段：

- `id`
- `question_id`
- `attempt_id`
- `due_date`
- `priority`：`high` / `medium` / `low`
- `reason`
- `status`：`pending` / `done` / `skipped`
- `generated_at`
- `completed_at`

设计原因：

- 复习任务是调度结果，不是题目本身
- 同一道题可以多次生成复习任务
- `reason` 让用户理解为什么要复习

### 5.10 `training_records`

训练记录汇总表。

字段：

- `id`
- `course_id`
- `module_id`
- `knowledge_point_id`
- `question_id`
- `attempt_id`
- `ai_review_id`
- `summary`
- `ai_summary_json`
- `evidence_flag`
- `editable_flag`
- `created_at`

设计原因：

- 首页和记录页需要快速查询，不想每次都跨多表拼接
- 训练记录是“训练闭环结果”的汇总
- `evidence_flag` 直接支持证据筛选
- 训练记录需要支持导出、AI 再分析和人工修订，所以必须是实体表
- `editable_flag` 用于控制哪些字段允许后续修订

### 5.11 `evidence_items`

证据记录表。

字段：

- `id`
- `training_record_id`
- `title`
- `content`
- `can_be_resume_line`
- `created_at`
- `updated_at`

设计原因：

- 证据是训练记录的二次整理，不改写原始数据
- `can_be_resume_line` 支持简历语句候选

### 5.12 `jobs`

后台任务表。

字段：

- `id`
- `job_type`：`import_course` / `generate_questions` / `review_attempt` / `build_dashboard`
- `entity_type`
- `entity_id`
- `status`：`pending` / `running` / `success` / `failed`
- `progress`
- `stage`
- `payload_json`
- `result_json`
- `error_code`
- `error_message`
- `created_at`
- `started_at`
- `finished_at`

设计原因：

- 导入、出题、讲评都可能是异步操作
- 用统一任务表比拆多个任务表更简单
- 便于前端展示进度和失败原因
- `progress` 让前端可以显示执行百分比
- `stage` 让任务状态机可解释，不会卡在中间态

### 5.13 `agent_invocations`

Agent 调用日志表。

字段：

- `id`
- `job_id`
- `provider`
- `cli_name`
- `command_line`
- `request_payload_path`
- `response_payload_path`
- `exit_code`
- `status`
- `error_message`
- `started_at`
- `finished_at`

设计原因：

- 任务和实际执行分离
- 每次调用都要可审计
- 后续重试不影响第一次失败记录

### 5.14 `app_settings`

应用设置表。

字段：

- `key`
- `value`
- `updated_at`

设计原因：

- 保存 AI Provider 默认值、数据目录、首页偏好等轻量配置
- 单机应用用 key-value 更直接

### 5.15 `backup_logs`

备份记录表。

字段：

- `id`
- `backup_type`：`local` / `github`
- `target`
- `status`：`pending` / `success` / `failed`
- `message`
- `created_at`

设计原因：

- 备份动作需要可追踪
- 用户明确倾向定期上传 GitHub
- 先记录备份行为，后续再接真正执行逻辑也不丢审计

---

## 6. 索引设计

建议索引：

- `courses(name, status)`
- `modules(course_id, order_no)`
- `knowledge_points(module_id, status)`
- `questions(course_id, module_id, status)`
- `question_versions(question_id, version_no)`
- `question_knowledge_points(question_id, knowledge_point_id)`
- `attempts(question_id, submit_at)`
- `ai_reviews(attempt_id, created_at)`
- `review_tasks(status, due_date, priority)`
- `training_records(course_id, created_at)`
- `evidence_items(training_record_id)`
- `jobs(status, created_at)`
- `jobs(status, stage, created_at)`
- `backup_logs(status, created_at)`

设计原因：

- 对应首页、课程页、练习页、复习页、记录页的常用查询
- 避免 MVP 阶段做过度索引

---

## 7. 关键状态策略

### 7.1 草稿和正式分离

- 课程可有 `draft` 状态
- 题目可有 `draft` 和 `published`
- 导入草稿和正式课程分离

原因：

- 避免 AI 生成内容未经确认直接污染正式数据

### 7.2 版本策略

- 题目版本用 `question_versions`
- 作答版本用 `attempts.version_no`
- AI 讲评结果单独保存

原因：

- 历史训练必须可回放
- 修改题目后不应破坏旧作答语义

### 7.3 `jobs` 状态机

任务状态：

- `pending`
- `running`
- `success`
- `failed`
- `canceled`

任务阶段示例：

- `queued`
- `preparing`
- `calling_agent`
- `parsing`
- `persisting`
- `done`
- `error`

规则：

- `pending -> running -> success`
- `pending -> running -> failed`
- `running -> failed`
- `running -> success`
- `pending -> canceled`
- `running -> canceled`
- 阶段必须能走到终态，不允许无限停在中间阶段

原因：

- 任务状态需要可解释
- 前端进度条需要明确终态
- 避免“看起来在跑，实际上卡死”的情况

### 7.4 软删除/归档

- 课程、题目优先归档，不做物理删除
- 物理删除仅限临时草稿或错误任务

原因：

- 训练记录和证据都依赖历史数据
- 用户更关心可回看，而不是强清理

---

## 8. 数据流落表方式

### 8.1 课程导入

1. 写入 `courses`
2. 创建 `jobs`
3. 记录 `agent_invocations`
4. 生成 `modules` 和 `knowledge_points`
5. 更新课程状态

### 8.2 题目生成

1. 创建 `jobs`
2. 记录 `agent_invocations`
3. 写入 `questions`
4. 写入 `question_versions`
5. 关联 `question_knowledge_points`

### 8.3 作答与讲评

1. 写入 `attempts`
2. 写入 `jobs`
3. 写入 `agent_invocations`
4. 写入 `ai_reviews`
5. 汇总到 `training_records`
6. 生成 `review_tasks`

### 8.4 证据沉淀

1. 从 `training_records` 选择记录
2. 写入 `evidence_items`
3. 标记 `evidence_flag`

### 8.5 备份流程

1. 定期导出 SQLite 文件和本地文件索引
2. 生成备份日志
3. 上传到 GitHub 私有仓库或指定备份仓库
4. 记录成功或失败状态

原因：

- GitHub 备份比外接磁盘更符合当前使用习惯
- 备份必须可追踪，不能只靠人工记忆

---

## 9. 为什么这样设计

### 9.1 为什么不把所有内容都塞进一张大表

- 大表会导致字段混乱
- 题目、作答、讲评、证据生命周期不同
- 后续版本更新和查询会变得难维护

### 9.2 为什么要有版本表

- AI 生成内容和人工修改内容都会变化
- 用户需要看到“当时答的是什么”
- 版本表是最直接的历史保留方式

### 9.3 为什么要有训练记录汇总表

- 首页和记录页查询频繁
- 如果每次都跨表 join，开发和调试会更重
- 汇总表能让界面更快更稳定

### 9.4 为什么要把原始输出放文件而不是只放数据库

- AI 原始输出可能较大
- 文件更容易导出、排查和人工查看
- 数据库只存摘要和路径即可

### 9.5 为什么用关联表连接知识点

- 一道题常常对应多个知识点
- 硬塞单字段会限制后续扩展
- 关联表更符合题目生成和统计需求

---

## 10. MVP 落地建议

MVP 第一版最少需要：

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

这套表已经足够支撑：

- 课程导入
- 章节和知识点维护
- 题目生成
- 作答和讲评
- 复习调度
- 训练记录
- 证据沉淀

---

## 11. 结论

- `training_records` 使用物理表
- `question_versions` 保存 `scoring_rubric_json`
- `jobs` 增加 `progress` 和 `stage`
- 备份采用定期上传 GitHub 的方式，外部磁盘不作为 MVP 主方案
