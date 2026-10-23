.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：小数不在允许的整数顺序集合中；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (6,6,1.5);
ROLLBACK;
