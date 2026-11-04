.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：零学分不在允许范围内；末尾回滚，不保留测试数据。
INSERT INTO courses ("id", "code", "title", "credits") VALUES (900,'NEW900','测试课程',0);
ROLLBACK;
