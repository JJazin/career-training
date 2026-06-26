# 职业训练台 前端 MVP

单用户、本地优先的职业训练系统前端。

## 命令

```bash
npm install
npm run dev       # 启动开发服务器
npm run build     # 构建
npm run test      # 运行行为测试
npm run smoke     # 运行冒烟用例
```

## 技术栈

- Vite
- TypeScript（原生 JS/TS，无 React/Vue）
- marked（Markdown 渲染）
- Vitest（测试）

## mock adapter

默认使用内存 mock adapter，接口形状与后端契约一致。切换真实后端时修改 `src/main.ts` 中的 `setAdapter(realAdapter)`。
