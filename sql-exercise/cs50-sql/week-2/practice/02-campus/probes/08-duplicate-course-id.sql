.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：课程编号不能重复；末尾回滚，不保留测试数据。
INSERT INTO courses ("id", "code", "title", "credits") VALUES (1,'NEW900','测试课程',3);
ROLLBACK;
