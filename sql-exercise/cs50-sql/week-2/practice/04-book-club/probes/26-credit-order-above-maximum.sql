.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：六超过允许的署名顺序；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (6,6,6);
ROLLBACK;
