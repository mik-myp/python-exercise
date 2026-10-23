.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：作者编号不能重复；末尾回滚，不保留测试数据。
INSERT INTO authors VALUES (1,'测试作者',NULL,NULL);
ROLLBACK;
