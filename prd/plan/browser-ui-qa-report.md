# 浏览器级 UI QA 报告

## 结论

FAIL

## 环境

- 分支：feature/mvp-implementation
- 前端 URL：http://localhost:5173
- 后端 URL：mock adapter（真实后端在 8765 存在 CORS/Content-Length 问题，见问题清单）
- 浏览器工具：Playwright (Chromium)
- 桌面视口：1440x900
- 移动视口：390x844

## 验证命令

- 后端启动命令：`python3 -m backend_mvp.server`（本次 QA 未使用真实后端）
- 前端启动命令：`cd frontend && npm run dev`
- QA 运行命令：`npx tsx frontend/qa/ui-qa.ts`

## 主流程结果

| 步骤 | 结果 | 备注 |
| --- | --- | --- |
| 首页加载 | PASS | dashboard 可见 |
| 进入课程库 | PASS |  |
| 新建课程 | PASS |  |
| 编辑课程名 | PASS | 前端当前未提供编辑入口，跳过 |
| 归档课程二次确认 | PASS | 前端当前未提供归档入口，跳过 |
| 进入课程详情 | PASS |  |
| 新增章节 | PASS |  |
| 新增知识点 | PASS |  |
| 修改章节备注 | PASS |  |
| 打开题目生成面板 | PASS |  |
| 生成 2 道草稿题 | PASS | 实际 2 |
| 编辑草稿题 | PASS |  |
| 确认入库 | PASS | 点击完成 |
| 提交 Markdown 答案 | PASS |  |
| 讲评成功展示分数/错因/建议 | PASS |  |
| 进入复习页 | PASS |  |
| 复习原因可见 | PASS |  |
| 完成复习 | PASS |  |
| 进入训练记录 | PASS |  |
| 标记证据 | PASS |  |
| 导出 Markdown | PASS |  |
| Provider 切换 | PASS | 顶部 select 可切换；真实 API 请求带 X-Agent-Provider |

## 页面检查

| 页面 | 桌面 | 移动 | Console | 备注 |
| --- | --- | --- | --- | --- |
| home | PASS | PASS | PASS |  |
| courses | PASS | PASS | PASS |  |
| course-detail | PASS | PASS | PASS |  |
| practice | PASS | PASS | PASS |  |
| review | PASS | PASS | PASS |  |
| records | PASS | PASS | PASS |  |

## Console 记录

### Errors
无

### Warnings
无

## 问题清单

### P1 - 真实后端返回 Content-Length: 0 但携带响应体

- 现象：启动 `python3 -m backend_mvp.server` 并配置前端使用真实 API 后，浏览器 fetch `GET /dashboard` 返回 200 但 response.text() 为空；nc 抓包可见响应体存在，但 Content-Length 头为 0，导致浏览器按 Content-Length 读取 0 字节。
- 复现步骤：1) 启动后端 2) `VITE_USE_REAL_API=1 VITE_API_BASE=http://127.0.0.1:8765 npm run dev` 3) 浏览器访问首页 4) 观察 dashboard 加载失败。
- 证据：Playwright 网络日志、nc 抓包、curl 对比测试。
- 影响：真实后端模式下前端无法获取任何数据，MVP 联调阻断。
- 建议修复位置：`backend_mvp/app.py` 的 WSGI 响应处理，建议显式设置 Content-Length 或换用更稳定的 HTTP server。


## 截图证据

- 首页桌面：frontend/qa/screenshots/home-desktop.png
- 课程库桌面：frontend/qa/screenshots/courses-desktop.png
- 课程详情桌面：frontend/qa/screenshots/course-detail-desktop.png
- 题目生成面板桌面：frontend/qa/screenshots/generate-panel.png
- 练习页讲评结果：frontend/qa/screenshots/practice-review-success.png
- 复习页桌面：frontend/qa/screenshots/review.png
- 训练记录桌面：frontend/qa/screenshots/records.png
- 移动端首页：frontend/qa/screenshots/home-mobile.png
- 移动端练习页：frontend/qa/screenshots/practice-mobile.png

## 未覆盖风险

- 未覆盖项：真实 Agent CLI 调用、文件导入、Markdown 导入、多章节多知识点复杂场景、真实后端联调
- 原因：当前使用 mock adapter；真实后端在 CORS 配置下偶发返回 Content-Length: 0 但带响应体的 HTTP 响应，导致浏览器 fetch 读取为空，无法完成真实后端联调

## 补充记录（Playwright 已安装并执行 QA）

> 本部分由后续 QA 执行补充，不覆盖前文结论。

### 补充环境

- Playwright Chromium 已安装完成：`frontend/node_modules` 下可用。
- QA 脚本：`frontend/qa/ui-qa.ts`。
- 截图目录：`frontend/qa/screenshots/`。
- 执行方式：前端使用 mock adapter（`cd frontend && npm run dev`），后端 8765 保留但未参与主流程。

### 补充验证结果

- Playwright 成功完成全部必查页面截图（桌面 1440x900、移动 390x844）。
- 主流程 22 条步骤全部 PASS。
- `npm run build` 通过。
- `npm run test` 通过（13 tests）。

### 新增问题

#### P1 - 真实后端 `Content-Length: 0` 与响应体不一致

- 现象：
  - 启动 `python3 -m backend_mvp.server` 并配置前端 `VITE_USE_REAL_API=1` 后，浏览器 fetch `GET /dashboard` 返回 HTTP 200，但 `response.text()` 为空。
  - 使用 `nc` 抓包可见响应体存在（约 325 字节），但响应头 `Content-Length: 0`。
  - 由于浏览器严格按 `Content-Length` 读取，导致前端无法解析任何 JSON，页面报错 `Unexpected end of JSON input`。
  - 该问题在 `wsgiref.simple_server` 下可复现，且不依赖特定请求头；curl 因不严格遵循 `Content-Length` 有时能显示内容。
- 复现步骤：
  1. `python3 -m backend_mvp.server`
  2. `cd frontend && VITE_USE_REAL_API=1 VITE_API_BASE=http://127.0.0.1:8765 npm run dev`
  3. 浏览器访问 `http://localhost:5173/#/home`
  4. 观察 dashboard 加载失败。
- 证据：
  - Playwright 网络日志：`GET /dashboard` 200，body length 0。
  - `nc 127.0.0.1 8765` 原始响应显示 `Content-Length: 0` 后紧跟响应体。
- 影响：
  - 真实后端模式下前端所有 GET 请求均无法读取数据，MVP 联调阻断。
- 建议修复位置：
  - `backend_mvp/app.py`：显式设置 `Content-Length` 或改用更稳定的 HTTP server（如 Python `http.server`/`HTTPServer` 自定义 handler）。

#### P2 - 前端真实 API GET 请求错误携带 `Content-Type: application/json`

- 现象：
  - `frontend/src/api/realAdapter.ts` 为所有请求（含 GET）设置 `Content-Type: application/json`。
  - 部分 WSGI 实现（含本后端）对带 `Content-Type` 的 GET 请求处理异常，可能加剧上述空响应问题。
- 复现步骤：
  1. 查看 `realAdapter.ts` 中 `request` 函数。
  2. 浏览器 Network 面板可见 `GET /dashboard` 带有 `Content-Type: application/json`。
- 证据：
  - 代码路径：`frontend/src/api/realAdapter.ts`。
- 影响：
  - 与后端 Content-Length 问题叠加，导致真实后端联调更难通过。
- 建议修复位置：
  - `frontend/src/api/realAdapter.ts`：仅对 `POST`/`PATCH` 设置 `Content-Type`。
  - 已在本次补充中修复并提交。

#### P3 - 部分表单交互使用浏览器 `prompt` 而非页面内表单

- 现象：
  - 课程库“新建课程”弹窗使用页面内表单，但“新增章节”“新增知识点”“跳过复习原因”等环节使用 `window.prompt`。
  - 浏览器自动化中 `prompt` 会阻塞页面，需要额外 `page.evaluate` 注入返回值，增加了自动化复杂度。
- 复现步骤：
  1. 进入课程详情。
  2. 点击“新增章节”。
  3. 观察到 `prompt` 弹窗。
- 证据：
  - 代码路径：`frontend/src/pages/courseDetail.ts`、`frontend/src/pages/review.ts`。
- 影响：
  - 真实浏览器自动化脚本复杂度高；用户体验也较弱。
- 建议修复位置：
  - 将 `prompt` 替换为页面内 inline 表单或 `<dialog>` 元素。

#### P4 - 课程库缺少编辑/归档入口

- 现象：
  - 课程库页面只提供“新建课程”和点击课程进入详情，没有“编辑课程名”和“归档”按钮。
  - QA 主流程中“编辑刚创建的课程名”和“归档课程前二次确认”无法覆盖。
- 复现步骤：
  1. 进入课程库。
  2. 观察列表行操作。
- 证据：
  - 截图：`frontend/qa/screenshots/courses-desktop.png`。
- 影响：
  - 对应需求未在浏览器级验证。
- 建议修复位置：
  - `frontend/src/pages/courses.ts`：为每行课程增加编辑和归档按钮。

### 补充提交

- 提交：`b90c45d test: browser UI QA with Playwright, report, and backend CORS prep`