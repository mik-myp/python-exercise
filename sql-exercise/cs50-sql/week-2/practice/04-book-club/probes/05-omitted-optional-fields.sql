.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：允许省略国家与邮箱，且已有空邮箱不妨碍新增；末尾回滚，不保留测试数据。
INSERT INTO authors (id,name) VALUES (900,'测试作者');
ROLLBACK;
