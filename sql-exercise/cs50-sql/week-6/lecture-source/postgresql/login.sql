-- 演示如何操作 PostgreSQL 数据库

-- 通过 Docker 启动 PostgreSQL 服务；这是 shell 命令
docker run --name postgres -p 5432:5432 -v /workspaces/$RepositoryName:/mnt -e POSTGRES_PASSWORD=crimson -d postgres

-- 登录；课堂示例密码为 crimson，须使用自己环境的凭据
psql postgresql://postgres@127.0.0.1:5432/postgres

-- 列出所有数据库
\l
\list

-- 创建数据库
CREATE DATABASE "mbta";

-- 连接到指定数据库；需另给数据库名
\c
\connect

-- 列出所有表
\dt

-- 查看指定表的结构
\d "cards"

-- 退出
\q
