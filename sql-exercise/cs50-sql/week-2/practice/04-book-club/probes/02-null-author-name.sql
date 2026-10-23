.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：作者姓名不能为空；末尾回滚，不保留测试数据。
INSERT INTO authors VALUES (900,NULL,NULL,NULL);
ROLLBACK;
