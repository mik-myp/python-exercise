-- 容器首次初始化（数据卷为空）时自动执行：
-- 1. 开发库 memory_v2（已由 POSTGRES_DB 创建）启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. 创建独立测试库 memory_v2_test（供 pytest 专用，不污染开发数据）
CREATE DATABASE memory_v2_test OWNER memory_v2_app;

\connect memory_v2_test
CREATE EXTENSION IF NOT EXISTS vector;
