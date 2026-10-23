-- 演示如何操作 PostgreSQL 数据库

-- 启动已有 Docker 容器；这是 shell 命令
docker start postgres

-- 登录；这是 shell 命令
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
