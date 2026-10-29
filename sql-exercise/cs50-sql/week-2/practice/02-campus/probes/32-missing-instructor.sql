.bail off
-- 独立探针：应被约束拒绝，出现约束错误。
-- 更新语句只是验证脚手架，不是本周作答语法；最后回滚，不保留测试数据。
PRAGMA foreign_keys = ON;
BEGIN;
UPDATE "courses" SET "instructor_id" = 999 WHERE "id" = 1;
ROLLBACK;
