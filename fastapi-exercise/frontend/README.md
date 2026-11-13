# 一页 · 我的阅读空间

最近更新：2026-11-13

基于 `../backend/memory` 的中文个人书架，使用 React、TypeScript、Ant Design、Tailwind、Axios 与 Vite+。

当前只代表旧内存版书单演示。S3 模型重设计后允许暂时失效，不作为 S3 或 SQLAlchemy 阶段3的验收内容；S7 将基于稳定 AI API 单独完成最小流式对话与审批界面。

协作约定见 [AGENTS.md](AGENTS.md)，Vite+ 工具链说明见 [VITE-PLUS.md](VITE-PLUS.md)，实施计划见 [docs/plans/2026-10-15-books-frontend.md](docs/plans/2026-10-15-books-frontend.md)。

## 启动

在后端目录运行：

```bash
cd fastapi-exercise/backend/memory
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

另开终端，在前端目录运行：

```bash
cd fastapi-exercise/frontend
vp install
vp dev
```

访问终端显示的地址，通常为 `http://localhost:5173`。先注册账号，再登录使用。后端使用内存存储，重启后账号和书单会清空；重新注册即可。登录凭证默认有效 30 分钟，刷新页面时会通过 `/user/me` 确认登录状态。

## 功能

- 用户注册、登录、当前用户和退出登录；接口返回 401 时提示重新登录。
- 阅读概览：全部、想读、在读、已读统计，以及在读书本入口。
- 个人书架：添加、详情、编辑、切换状态和确认删除。
- 按书名、作者搜索；按阅读状态筛选。
- 加载、空书架、无搜索结果、网络故障和接口错误提示。
- 适配桌面与手机。书封是根据书名生成的文字样式，不代表真实封面。

## 接口配置

`src/utils/request.ts` 导出 Axios 实例，默认 `baseURL` 为 `/api`，超时 10 秒。开发服务器将 `/api` 转发到 `http://127.0.0.1:8000` 并去除前缀，因此无需修改后端 CORS 配置。

可将 `.env.example` 复制为 `.env.local`，设置 `VITE_API_BASE_URL`。修改环境变量后重启开发服务器。若改用其他后端端口，同步修改 `vite.config.ts` 的 `server.proxy` 目标。

| 接口             | 请求方式             | 用途               |
| ---------------- | -------------------- | ------------------ |
| `/health`        | GET                  | 登录页连接状态     |
| `/user/register` | POST JSON            | 注册               |
| `/user/login`    | POST 表单编码        | 登录               |
| `/user/me`       | GET Bearer token     | 当前用户           |
| `/books/`        | GET / POST           | 图书列表 / 创建    |
| `/books/{id}`    | GET / PATCH / DELETE | 详情 / 更新 / 删除 |

书本状态为 `want`、`reading`、`finished`；页面显示为想读、在读、已读。搜索和筛选在前端进行，不向后端发送未支持的查询参数。删除成功为 204 空响应。

## 目录

```text
src/
  api/           # 用户与图书接口
  components/    # 登录保护、书封、图书表单和详情
  context/       # 共享状态类型与 hooks
  providers/     # 登录状态、书单状态
  pages/         # 登录注册、概览、我的书架
  layout/        # 导航与整体布局
  router/        # 页面路由
  types/         # 接口数据类型
  utils/         # Axios、错误解析、凭证与状态标签
```

## 检查与构建

```bash
vp check
vp run build
```

当前未添加测试框架或自动化测试。

生产部署时，将 `dist` 部署到静态服务器，并为 `/api` 配置到后端的反向代理；页面路由需回退到 `index.html`。也可在构建时指定允许跨域的后端地址。Vite 开发代理配置不会写进构建产物。
