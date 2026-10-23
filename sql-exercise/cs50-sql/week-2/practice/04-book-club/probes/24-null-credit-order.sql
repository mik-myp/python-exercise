.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：署名顺序不能为空；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (6,6,NULL);
ROLLBACK;
