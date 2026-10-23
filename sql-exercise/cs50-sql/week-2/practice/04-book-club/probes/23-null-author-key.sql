.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：组合主键中的作者编号不能为空；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (6,NULL,1);
ROLLBACK;
