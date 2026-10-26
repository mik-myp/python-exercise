.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：小数学分不在允许的整数集合中；末尾回滚，不保留测试数据。
INSERT INTO courses VALUES (900,'NEW900','测试课程',2.5);
ROLLBACK;
