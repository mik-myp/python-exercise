.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：允许最大署名顺序五，并允许之前的位置空缺；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (6,6,5);
ROLLBACK;
