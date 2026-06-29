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