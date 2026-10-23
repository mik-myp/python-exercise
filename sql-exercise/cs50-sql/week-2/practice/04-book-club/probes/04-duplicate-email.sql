.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：非空联系邮箱不能重复；末尾回滚，不保留测试数据。
INSERT INTO authors VALUES (900,'测试作者',NULL,'lin.author@example.test');
ROLLBACK;
