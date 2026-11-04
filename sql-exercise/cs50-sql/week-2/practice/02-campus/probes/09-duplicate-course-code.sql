.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：课程代码不能重复；末尾回滚，不保留测试数据。
INSERT INTO courses ("id", "code", "title", "credits") VALUES (900,'CS101','测试课程',3);
ROLLBACK;
