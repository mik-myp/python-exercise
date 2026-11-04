.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：允许六学分的上边界；末尾回滚，不保留测试数据。
INSERT INTO courses ("id", "code", "title", "credits") VALUES (900,'NEW900','测试课程',6);
ROLLBACK;
