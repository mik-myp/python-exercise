.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：署名不能引用不存在的书；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (999,1,1);
ROLLBACK;
