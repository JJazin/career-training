# 职业训练台 后端设计

> 版本：v0.1  
> 范围：单用户、本地优先、SQLite、Agent CLI 接入  
> 目标：支撑“课程 -> 章节 -> 题目 -> 作答 -> 讲评 -> 复习 -> 证据”的稳定闭环

---

## 1. 设计目标

- 支持单机部署
- 支持单用户使用
- 保留全部训练历史
- 允许 AI 结果失败后重试
- 允许人工编辑 AI 生成结果
- 让每条训练链路都可追溯

## 2. 设计原则

- 单体优先，不拆分微服务
- 业务逻辑集中，避免跨层散落
- 原始数据与人工修订数据分开保存
- 任何生成类结果都要可回放
- 任何历史记录都不能被直接覆盖
- 后端以“可恢复”为第一要求

## 3. 后端总体架构

后端采用一个单体应用，内部按职责分成几个模块：

- `course-ingest`：课程导入与章节解析
- `content-model`：课程、章节、知识点维护
- `question-gen`：题目生成与草稿管理
- `practice`：作答、评分、讲评、追问
- `review`：复习任务计算与回写
- `evidence`：训练证据与简历语句候选
- `agent-adapter`：统一封装 Kimi / Claude Codex / CodeWhale CLI
- `analytics`：统计、趋势、薄弱点
- `file-store`：本地文件读写与原始输出保存

## 4. 模块设计

### 4.1 课程导入模块 `course-ingest`

职责：

- 创建课程导入草稿
- 接收 URL 或本地 Markdown
- 解析章节树
- 生成课程结构草案

输入：

- 课程名
- 课程来源类型
- 来源 URL / 文件路径
- 用户备注

输出：

- 课程基本信息
- 章节草稿
- 可选知识点草稿

规则：

- 导入结果先进入草稿态
- 草稿可人工编辑后再确认
- 导入失败不能污染正式课程数据

### 4.2 内容模型模块 `content-model`

职责：

- 维护课程、章节、知识点
- 维护课程状态
- 维护章节掌握度
- 提供课程详情查询

能力：

- 新增课程
- 编辑课程
- 归档课程
- 编辑章节顺序
- 编辑知识点名称和备注

规则：

- 课程是最高层对象
- 章节属于课程
- 知识点属于章节
- 历史训练记录不随结构改动失效

### 4.3 题目生成模块 `question-gen`

职责：

- 按章节和知识点生成题目草稿
- 支持题型、难度、数量控制
- 支持题目预览、编辑、确认入库

流程：

1. 接收章节和知识点范围
2. 拼装生成提示词
3. 调用 Agent CLI
4. 解析返回内容
5. 生成题目草稿
6. 等待用户确认入库

规则：

- 生成结果不直接成为正式题库
- 草稿可删除、修改、重生成
- 生成结果必须保留原始输出

### 4.4 练习模块 `practice`

职责：

- 保存作答
- 调用 AI 讲评
- 保存分数、错因、建议
- 支持追问与补充备注

流程：

1. 用户在练习页提交答案
2. 后端保存作答版本
3. 触发 AI 讲评
4. 保存讲评结果
5. 生成训练记录
6. 回写复习建议

规则：

- 作答先保存，再讲评
- 讲评失败不影响作答落库
- 作答可多版本保存
- AI 讲评结果可人工修订，但原始输出要保留

### 4.5 复习模块 `review`

职责：

- 计算今日复习任务
- 根据分数和时间生成优先级
- 支持复习后回写掌握度

复习触发条件：

- 低分题优先
- 最近错题优先
- 到期复习优先
- 用户手动标记优先

规则：

- 不做复杂算法，先用可解释规则
- 每条任务都必须有原因
- 完成后更新下一次复习时间

### 4.6 证据模块 `evidence`

职责：

- 标记训练记录是否可作为证据
- 记录简历句候选
- 支持导出 Markdown

规则：

- 证据必须可回溯到作答和讲评
- 证据不改写原始训练内容
- 证据只是训练内容的可用摘录

### 4.7 Agent 适配模块 `agent-adapter`

职责：

- 统一 Kimi / Claude Codex / CodeWhale 的调用方式
- 统一输入格式
- 统一输出格式
- 保存调用日志

输入：

- provider
- cli 命令
- prompt
- 结构化上下文

输出：

- raw output
- parsed json
- exit code
- 耗时

规则：

- 不允许业务层直接拼 CLI 命令
- 不允许业务层直接依赖具体 provider 输出格式
- 任何失败都要记录可重试原因

### 4.8 统计模块 `analytics`

职责：

- 课程进度统计
- 薄弱知识点统计
- 训练趋势统计
- 复习完成率统计

规则：

- 只读，不写业务数据
- 所有统计都基于现有事实数据
- 允许后续离线重算

## 5. 核心业务流

### 5.1 课程导入流

`创建课程 -> 导入草稿 -> 解析章节 -> 编辑确认 -> 课程正式生效`

### 5.2 出题流

`选择章节 -> 设定题型/难度/数量 -> 调用 Agent -> 预览草稿 -> 人工编辑 -> 确认入库`

### 5.3 练习流

`打开题目 -> 填写答案 -> 保存作答 -> 调用讲评 -> 保存评分和错因 -> 生成复习建议`

### 5.4 复习流

`生成今日任务 -> 用户完成复习 -> 重新评分 -> 更新下次复习时间`

### 5.5 证据流

`训练记录 -> 用户标记证据 -> 生成简历句候选 -> 导出 Markdown`

## 6. 接口设计

### 6.1 接口分组

- 课程与章节
- `POST /courses`
- `GET /courses`
- `GET /courses/{id}`
- `POST /courses/{id}/import`
- `POST /courses/{id}/archive`
- `POST /courses/{id}/modules`
- `PATCH /modules/{id}`
- `PATCH /knowledge-points/{id}`
- `POST /modules/{id}/knowledge-points`

- 题目与作答
- `POST /courses/{id}/generate-questions`
- `POST /questions/{id}/attempts`
- `GET /questions/{id}`
- `PATCH /questions/{id}`
- `POST /questions/{id}/publish`
- `POST /attempts/{id}/review`
- `GET /attempts/{id}`

- 复习与记录
- `GET /review/today`
- `POST /review/{id}/complete`
- `POST /evidence`
- `GET /records`
- `GET /dashboard`

### 6.2 接口约束

- 写接口返回统一结构
- 读接口支持分页或固定排序
- 生成类接口返回草稿态结果
- 所有关键资源都要能追溯到 `course_id`
- 历史数据不允许被更新接口直接覆盖
- 所有 PATCH 只允许修改当前版本草稿或元信息
- 所有生成类接口都要支持幂等重试
- 所有详情接口都要返回最小可渲染数据

### 6.3 统一返回结构

```json
{
  "success": true,
  "data": {},
  "error": null
}
```

失败时：

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "AI_PARSE_FAILED",
    "message": "AI 输出无法解析",
    "detail": "..."
  }
}
```

### 6.4 关键接口草案

#### 6.4.1 创建课程

`POST /courses`

请求：

```json
{
  "name": "网络协议",
  "source_type": "url",
  "source_url": "https://time.geekbang.org/column/article/92378",
  "note": "极客时间课程"
}
```

返回：

```json
{
  "success": true,
  "data": {
    "id": "course_001",
    "name": "网络协议",
    "status": "draft"
  },
  "error": null
}
```

#### 6.4.2 课程列表

`GET /courses?status=active&query=网络&page=1&page_size=20`

返回课程列表、进度、最近训练时间、归档状态。

#### 6.4.3 课程详情

`GET /courses/{id}`

返回：

- 课程基本信息
- 章节树
- 知识点列表
- 最近错题
- 最近练习
- 课程统计

#### 6.4.4 导入课程

`POST /courses/{id}/import`

请求：

```json
{
  "import_type": "markdown",
  "source_path": "/path/to/course.md"
}
```

返回：

- 导入任务 id
- 草稿章节树
- 解析状态

说明：

- 导入是异步任务
- 失败后保留草稿和错误原因

#### 6.4.5 新增章节

`POST /courses/{id}/modules`

请求：

```json
{
  "title": "TCP 基础",
  "order_no": 3,
  "note": "手动补充章节"
}
```

#### 6.4.6 更新章节

`PATCH /modules/{id}`

请求：

```json
{
  "title": "TCP 与 UDP",
  "order_no": 4,
  "status": "learning"
}
```

#### 6.4.7 更新知识点

`PATCH /knowledge-points/{id}`

请求：

```json
{
  "title": "TCP 三次握手",
  "mastery_level": 52,
  "note": "重点关注重传和超时"
}
```

#### 6.4.8 生成题目

`POST /courses/{id}/generate-questions`

请求：

```json
{
  "module_id": "module_003",
  "knowledge_point_ids": ["kp_1", "kp_2"],
  "question_type": ["short_answer", "scenario"],
  "difficulty": "medium",
  "count": 5
}
```

返回：

- 草稿题目列表
- 原始 AI 输出
- 解析状态

#### 6.4.9 查看题目

`GET /questions/{id}`

返回：

- 题面
- 参考答案
- 评分要点
- 所属课程/章节/知识点
- 历史作答摘要

#### 6.4.10 更新题目草稿

`PATCH /questions/{id}`

说明：

- 仅允许修改草稿题目或可编辑字段
- 已发布题目通过新版本方式调整

#### 6.4.11 发布题目

`POST /questions/{id}/publish`

说明：

- 草稿题目确认入库
- 发布后进入正式题库

#### 6.4.12 提交作答

`POST /questions/{id}/attempts`

请求：

```json
{
  "answer_text": "我的作答内容",
  "answer_format": "markdown",
  "tag_ids": ["weak-point"]
}
```

返回：

- 作答记录 id
- 当前版本号
- 是否已触发讲评任务

#### 6.4.13 讲评作答

`POST /attempts/{id}/review`

请求：

```json
{
  "provider": "claude-codex",
  "mode": "review"
}
```

返回：

- 分数
- 错因
- 建议
- 原始输出
- 解析结果

#### 6.4.14 查看作答

`GET /attempts/{id}`

返回：

- 用户答案
- AI 讲评
- 评分
- 复习建议
- 是否可作为证据

#### 6.4.15 今日复习任务

`GET /review/today`

返回：

- 今日待复习列表
- 每题复习原因
- 优先级
- 到期时间

#### 6.4.16 完成复习

`POST /review/{id}/complete`

请求：

```json
{
  "score": 88,
  "note": "已复习并补充理解"
}
```

说明：

- 完成后回写复习时间和掌握度

#### 6.4.17 标记证据

`POST /evidence`

请求：

```json
{
  "training_record_id": "tr_001",
  "title": "支付对账能力证明",
  "content": "可用于简历/面试的片段",
  "can_be_resume_line": true
}
```

#### 6.4.18 首页汇总

`GET /dashboard`

返回：

- 今日训练
- 今日复习
- 薄弱知识点
- 最近 AI 讲评
- 本周趋势

### 6.5 错误码建议

- `VALIDATION_FAILED`
- `NOT_FOUND`
- `AI_CALL_FAILED`
- `AI_PARSE_FAILED`
- `FILE_WRITE_FAILED`
- `DB_WRITE_FAILED`
- `TASK_RETRYABLE`
- `TASK_NON_RETRYABLE`
- `CONFLICT_DRAFT_STATE`

## 7. 数据一致性

- 课程删除不做物理删除，默认归档
- 章节变更不影响历史作答引用
- 题目草稿和正式题目分开
- 作答和讲评分版本保存
- 原始 AI 输出单独保存
- 证据记录只引用，不复制主数据

## 8. 任务与重试

### 8.1 需要后台任务的场景

- 导入课程
- 生成题目
- 调用 AI 讲评
- 生成今日复习任务
- 计算统计指标

### 8.2 重试规则

- Agent 调用失败允许重试
- 解析失败允许人工修正后继续
- 失败任务保留上下文
- 重试不覆盖首次失败记录

## 9. 存储与文件

### 9.1 SQLite 存储

保存：

- 课程、章节、知识点
- 题目、作答、讲评
- 复习任务
- 证据
- 调用日志

### 9.2 本地文件存储

保存：

- 课程导入源文件
- AI 原始输出
- Markdown 导出内容
- 附加证据材料

## 10. 错误处理

- 导入失败：保留草稿，提示失败原因
- 生成失败：保留已生成题目，支持重试
- 讲评失败：先保留作答，再补讲评
- 复习生成失败：允许手动进入题目
- 文件写入失败：提示目录和权限问题

## 11. 日志与审计

必须记录：

- 谁发起了操作
- 操作类型
- 操作时间
- 输入参数摘要
- Agent provider
- CLI exit code
- 原始输出位置
- 失败原因

## 12. MVP 交付边界

MVP 后端必须实现：

- 课程管理
- 章节和知识点管理
- 题目生成
- 作答与讲评
- 今日复习
- 训练记录
- 证据标记
- Agent CLI 适配

MVP 不做：

- 多用户
- 权限系统
- Docker 部署
- 分布式任务队列
- 复杂推荐算法
- 在线协作

## 13. 待确认项

- 后端框架最终选型
- 接口返回结构是否需要统一错误码表
- 是否需要后台任务队列
- 是否需要自动备份
- 是否需要简单管理页查看 Agent 调用日志
