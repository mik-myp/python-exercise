.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：课程代码不能为空；末尾回滚，不保留测试数据。
INSERT INTO courses ("id", "code", "title", "credits") VALUES (900,NULL,'测试课程',3);
ROLLBACK;
