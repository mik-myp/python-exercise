# Memory v2 · 01：Docker 基础与 PostgreSQL 环境

最近更新：2026-11-25

进入 Memory v2 后，数据从内存字典切到真实的 PostgreSQL。为了后续 Stage 3 直接用上 `pgvector`，又不污染 Mac 本机环境，我们用 Docker Compose 拉起一套独立的 PostgreSQL 17。

---

## 1. Docker 的四个核心概念

对应 Docker Desktop 左侧菜单，用“类和对象”类比最容易记：

| 概念 | 编程类比 | 在本项目里是什么 |
|---|---|---|
| **Image（镜像）** | 类 / 只读安装包 | `pgvector/pgvector:pg17`（内置 PG 17 + `pgvector`） |
| **Container（容器）** | 实例 | 跑起来的独立数据库进程，可随时删了重建 |
| **Volume（数据卷）** | 外接硬盘 | `memory_v2_pgdata`，挂到 PG 数据目录，删容器不丢数据 |
| **Port Mapping（端口映射）** | 门牌号转发 | `127.0.0.1:5433:5432`，避开本机已占用的 `5432` |

**`docker-compose.yml`** 就像前端的 `package.json`：把镜像、账号、端口和数据卷写在一份文件里，一条 `docker compose up -d` 拉起全部依赖，不用每次手敲长命令。

---

## 2. 本项目容器配置拆解

容器由两份文件配合工作：[docker-compose.yml](../docker-compose.yml) 与 [docker/init-db.sql](../docker/init-db.sql)。

### ① 容器声明：[docker-compose.yml](../docker-compose.yml)

```yaml
services:
  postgres:
    # 官方 pgvector 镜像：内置 PostgreSQL 17 + vector 扩展（Stage 3 RAG 直接复用）
    image: pgvector/pgvector:pg17
    container_name: memory-v2-postgres
    environment:
      POSTGRES_USER: memory_v2_app
      POSTGRES_PASSWORD: memory_v2_dev_password
      POSTGRES_DB: memory_v2
    ports:
      # 宿主机 5433 -> 容器内 5432，避开本机已占用的 5432 端口；仅绑定本机回环地址
      - "127.0.0.1:5433:5432"
    volumes:
      # 命名数据卷：删除或重建容器后，数据库数据依然保留
      - memory_v2_pgdata:/var/lib/postgresql/data
      # 首次初始化（仅数据卷为空时）自动执行：启用 vector 扩展并创建独立测试库
      - ./docker/init-db.sql:/docker-entrypoint-initdb.d/01-init-db.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U memory_v2_app -d memory_v2"]
      interval: 5s
      timeout: 5s
      retries: 10

volumes:
  memory_v2_pgdata:
```

### ② 首次初始化：[docker/init-db.sql](../docker/init-db.sql)

```sql
-- 1. 给开发库 memory_v2 启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. 额外建一个独立测试库 memory_v2_test，给以后跑 pytest 专用
CREATE DATABASE memory_v2_test OWNER memory_v2_app;

\connect memory_v2_test
CREATE EXTENSION IF NOT EXISTS vector;
```

一开始就拆出 `memory_v2`（开发库）和 `memory_v2_test`（测试库），以后跑 `pytest` 可以放手清空重建测试库，绝不污染开发数据。

---

## 3. 两个最容易踩的坑

### 坑 1：`init-db.sql` 只在“数据卷为空”时跑一次

PostgreSQL 镜像启动时会检查 `/var/lib/postgresql/data` 是否为空：

- **空卷（首次启动）**：自动执行 `/docker-entrypoint-initdb.d/` 下的 `.sql` 脚本。
- **已有数据（再次重启）**：直接跳过，不再执行。

> **改了 `init-db.sql` 怎么生效？**
> 光靠 `docker compose restart` 或 `down && up` 没用。要么进 `psql` 手工补跑 SQL，要么 `docker compose down -v` 清空数据卷再重拉。

### 坑 2：容器内端口 `5432` vs 宿主机端口 `5433`

```text
宿主机 Python (.env) ──► 127.0.0.1:5433 ══[端口映射]══► 容器内 PostgreSQL :5432
```

在容器里用 `psql` 查 `inet_server_port()`，看到的是容器内部端口 **`5432`**。

宿主机 `.env` 里的 `DATABASE_URL` 是从容器外面连进去的，必须写映射端口 **`5433`**，否则会连到本机其他 PG 实例或直接报连接被拒绝。

---

## 4. 日常高频命令

在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录执行：

### 启停与排错

```bash
docker compose up -d              # 后台拉起（首次自动拉镜像并执行 init-db.sql）
docker compose ps                 # 查看容器运行与健康检查状态
docker compose logs -f postgres   # 实时跟踪 PostgreSQL 日志
```

### 核查与清理

```bash
# 只读核查：列出所有数据库（\l）和已安装扩展（\dx）
docker compose exec postgres psql -U memory_v2_app -d memory_v2 -c "\l" -c "\dx"

docker compose stop               # 停止容器（保留数据卷）
docker compose down               # 移除容器（保留数据卷）
docker compose down -v            # ⚠️ 危险：移除容器并彻底删除数据卷，数据归零
```

---

## 5. 30 秒速查 Q&A

### Q1：修改了 `docker/init-db.sql`，重启容器为什么没生效？

`init-db.sql` 只有在数据卷 `/var/lib/postgresql/data` 为空时才会执行一次。已有数据的库要么手动进 `psql` 补跑 SQL，要么执行 `docker compose down -v` 清空数据卷后重建。

### Q2：明明 PostgreSQL 默认端口是 `5432`，为什么 `.env` 里要写 `5433`？

`5432` 是容器内部监听的端口，`docker-compose.yml` 通过 `127.0.0.1:5433:5432` 把它映射到宿主机的 `5433`。宿主机上的 Python 和 `alembic` 从容器外连接，必须填宿主机端口 `5433`。

### Q3：`docker compose down` 和 `docker compose down -v` 差在哪？

`down` 只移除容器，命名数据卷 `memory_v2_pgdata` 还在，下次 `up -d` 数据全在；加上 `-v` 会连数据卷一起删掉，库里所有表和数据直接清零。

---

## 参考资料

- [Docker Compose 概览](https://docs.docker.com/compose/)
- [pgvector 官方仓库](https://github.com/pgvector/pgvector)
