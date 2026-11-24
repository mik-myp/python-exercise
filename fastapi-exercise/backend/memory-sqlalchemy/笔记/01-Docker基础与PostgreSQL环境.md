# Memory v2 · 01：Docker 基础与 PostgreSQL 环境

最近更新：2026-11-24

Stage 1 起使用 Docker Compose 运行 PostgreSQL 17（内置 `pgvector` 扩展），避免本机手工编译扩展或污染其他练习库。本篇厘清 Docker 核心概念与本项目的容器配置。

---

## 1. Docker 四个核心概念（对应 Docker Desktop 左侧菜单）

| 概念 | 面向对象类比 | 在本项目中的实际含义 |
|---|---|---|
| **Image（镜像）** | **类（Class）/ 只读安装包** | 打包好的运行环境模板。本项目用 `pgvector/pgvector:pg17`：官方预装了 PostgreSQL 17 + `pgvector` 向量插件。 |
| **Container（容器）** | **实例（Instance）** | 把镜像跑起来的独立进程环境。可随时启停、删除、重建，彼此完全隔离。 |
| **Volume（数据卷）** | **外接移动硬盘** | 容器本身删了内部文件就没了；把 `/var/lib/postgresql/data` 挂到命名卷 `memory_v2_pgdata`，重建容器后数据仍在。 |
| **Port Mapping（端口映射）** | **门牌号转发** | 容器内 PG 监听 `5432`；为避开 Mac 本机已占用的 `5432`，映射为 `127.0.0.1:5433:5432`（宿主机连 `5433` → 转入容器 `5432`）。 |

**`docker-compose.yml`** 就像前端的 `package.json`：把镜像、环境变量、端口映射、数据卷声明在一份文件里，一条命令拉起整套依赖。

---

## 2. 本项目容器配置拆解

关键配置在 [docker-compose.yml](../docker-compose.yml) 与 [docker/init-db.sql](../docker/init-db.sql)：

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg17
    container_name: memory-v2-postgres
    environment:
      POSTGRES_USER: memory_v2_app
      POSTGRES_PASSWORD: memory_v2_dev_password
      POSTGRES_DB: memory_v2
    ports:
      - "127.0.0.1:5433:5432"   # 仅绑定本机回环，不对外网暴露
    volumes:
      - memory_v2_pgdata:/var/lib/postgresql/data
      # 仅在数据卷首次为空时执行：给开发库启 vector，并额外建独立测试库 memory_v2_test
      - ./docker/init-db.sql:/docker-entrypoint-initdb.d/01-init-db.sql:ro
```

**两个容易踩的细节**：
- `/docker-entrypoint-initdb.d/` 里的初始化 SQL **只在数据卷为空（首次启动）时执行一次**；改了 `init-db.sql` 想重跑，需清空卷（`docker compose down -v`）或手工在 `psql` 里执行。
- 容器里 `psql` 查 `inet_server_port()` 返回的是容器内部端口 `5432`；宿主机 Python 代码 `.env` 里填的 `DATABASE_URL` 端口必须写宿主机映射端口 **`5433`**。

---

## 3. 日常高频命令

在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录执行：

```bash
# 后台拉起容器（首次自动下载镜像）
docker compose up -d

# 查看容器运行与健康状态
docker compose ps

# 实时查看 PostgreSQL 日志
docker compose logs -f postgres

# 进入容器查看数据库列表与已安装扩展（只读）
docker compose exec postgres psql -U memory_v2_app -d memory_v2 -c "\l" -c "\dx"

# 停止容器 / 移除容器（两者都保留数据卷）
docker compose stop
docker compose down

# 危险：删除容器并彻底清空数据卷（所有库数据归零）
docker compose down -v
```

---

## 参考资料

- [Docker Compose 概览](https://docs.docker.com/compose/)
- [pgvector 官方仓库](https://github.com/pgvector/pgvector)
