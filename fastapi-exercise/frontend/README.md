# Memory 书架前端

最近更新：2026-12-07

这是 Memory v1 内存版与 v2 数据库版的演示与联调前端（基于 **Base UI 版 shadcn/ui + Tailwind CSS v4 + Zustand + TanStack Query + React Hook Form/Zod + 原生 Fetch/SSE**），采用全新设计的「静默书斋 · Studio Workbench」浅/暗双色工作台布局（藏书扉页登录、左侧固定书斋导览栏与环境舱、书脊目录书架、双栏手稿台笔记、无框伴读台与精算流水账本）。两版账号和数据严格按 `v1/v2 × mock/real` 四象限隔离，实际后端进度见[学习背景](../../学习背景.md)。

## 启动

需要 Node.js 26 和 pnpm 11，并安装 [Vite+](https://viteplus.dev/) 命令行工具。在本目录运行：

```bash
pnpm install
pnpm run dev
```

浏览器打开命令输出的本地地址（通常是 `http://localhost:5173`）。默认使用 **Mock 演示**；可自行注册，也可以选择“体验示例书架”。演示账号和数据只保存在当前页面的内存中，刷新页面会清空，不能用于验收后端。登录 token 也仅保存在页面内存，刷新后需要重新登录。不要在 mock 中使用真实密码或个人信息。

## 连接真实后端

左侧书斋导览栏底部的环境舱（登录页位于左侧深松绿扉页底部，移动端收进左上角抽屉菜单）可分别选择 v1/v2 以及各自的 Mock 或真实接口；切换不会复制账号、token 或数据。默认真实接口地址：

- v1：`http://127.0.0.1:8001/api/v1`
- v2：`http://127.0.0.1:8002/api/v2`

需要修改时，在本目录创建 `.env.local`，例如：

```dotenv
VITE_V1_API_URL=http://127.0.0.1:8001/api/v1
VITE_V2_API_URL=http://127.0.0.1:8002/api/v2
```

修改环境变量后重启前端。默认由浏览器直接请求后端，后端须按浏览器地址栏中的前端源（协议、主机、端口）配置 [CORS](https://fastapi.tiangolo.com/tutorial/cors/)；不能把密钥写进 `VITE_` 变量。真实接口不可达时页面显示连接错误，不会自动切换 Mock。v1 服务重启后账号和书架会清空，需重新注册并登录。

Mock 通过 MSW service worker 拦截本地 `/__mock/` 路径，因此需要 localhost 或安全上下文。健康检查只表示对应服务能响应，不保证其他接口已实现。

## 检查

```bash
pnpm run check
pnpm run build
```

本项目按协作约定不引入测试框架。除上述检查外，应在浏览器核对两版交互及已经实现的真实接口。

2026-12-07 已完成 Base UI 版 shadcn/ui 重构并通过真实浏览器联调，覆盖注册冲突、书架 CRUD、评分日期与清空、标签管理和关联、分页组合筛选、读书笔记创建、AI 会话创建、调用账本读取、四种会话隔离、真实 401 退出与 390px 移动端。

可重复执行的脚本为 [`scripts/verify_v2.py`](scripts/verify_v2.py)。它在 `memory_v2_test` 创建临时 schema，启动独立的 v1/v2 后端及前端，结束时关闭服务并删除该 schema；不使用开发库数据。需先安装本目录依赖，并让 8001、8002、5173 端口空闲。

进入 `fastapi-exercise/backend/memory-sqlalchemy` 后执行：

```bash
uv run --with playwright==1.65.2 python -m playwright install chromium
uv run --with playwright==1.65.2 python ../../frontend/scripts/verify_v2.py
```

隔离原理与联调说明见 [笔记 24](../backend/memory-sqlalchemy/笔记/24-前端真实联调踩坑与临时Schema隔离.md)。

## 文档入口

- [前端协作约定](AGENTS.md)：前端任务的协作与验证方式。
- [前端集成与版本切换](INTEGRATION.md)：两版契约、数据来源和会话隔离。
- [Memory 总体设计](../DESIGN.md)：业务范围与后端接口文档。
