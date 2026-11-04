.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：不同课程允许同名；末尾回滚，不保留测试数据。
INSERT INTO courses ("id", "code", "title", "credits") VALUES (900,'NEW900','计算入门',3);
ROLLBACK;
