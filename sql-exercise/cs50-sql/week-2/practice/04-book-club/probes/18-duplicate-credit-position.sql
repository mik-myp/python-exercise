.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：同一本书不能把一个署名顺序分给不同作者；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (1,2,1);
ROLLBACK;
