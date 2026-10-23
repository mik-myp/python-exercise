.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：一八九九年早于允许范围；末尾回滚，不保留测试数据。
INSERT INTO books VALUES (900,'测试书','AI-BOOK-900',1899);
ROLLBACK;
