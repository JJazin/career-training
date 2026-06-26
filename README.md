# Career Training Backend MVP

单用户、本地优先的后端 MVP，使用 Python 标准库、SQLite 和本地文件存储跑通：

`课程 -> 章节/知识点 -> 题目草稿 -> 发布 -> 作答 -> AI 讲评 -> 复习 -> 证据 -> dashboard`

## 运行

```bash
python3 -m backend_mvp.server
```

默认启动地址：

- `http://127.0.0.1:8765`

默认数据目录：

- `./.local/backend-data`

可选环境变量：

- `CAREER_TRAINING_HOST`
- `CAREER_TRAINING_PORT`
- `CAREER_TRAINING_DATA_DIR`
- `CAREER_TRAINING_AGENT_CLI`
- `CAREER_TRAINING_PROVIDER`

默认 provider 为 `fake`，用于本地测试和冒烟。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 冒烟

```bash
python3 scripts/smoke_backend_mvp.py
```

脚本会自动启动临时服务并跑通 13 步主链路。

## 主要接口

- `GET /health`
- `POST /courses`
- `GET /courses`
- `GET /courses/{id}`
- `POST /courses/{id}/archive`
- `POST /courses/{id}/modules`
- `PATCH /modules/{id}`
- `POST /modules/{id}/knowledge-points`
- `PATCH /knowledge-points/{id}`
- `POST /courses/{id}/import`
- `POST /courses/{id}/generate-questions`
- `GET /questions/{id}`
- `PATCH /questions/{id}`
- `POST /questions/{id}/publish`
- `POST /questions/{id}/attempts`
- `GET /attempts/{id}`
- `POST /attempts/{id}/review`
- `GET /review/today`
- `POST /review/{id}/complete`
- `GET /records`
- `POST /evidence`
- `GET /dashboard`
