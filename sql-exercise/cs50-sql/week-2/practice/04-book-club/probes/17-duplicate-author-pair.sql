.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：同一本书同一作者不能重复，即使换署名顺序；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (1,1,3);
ROLLBACK;
