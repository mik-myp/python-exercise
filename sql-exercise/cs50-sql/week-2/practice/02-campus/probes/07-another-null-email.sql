.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：已有空邮箱时仍允许省略邮箱；末尾回滚，不保留测试数据。
INSERT INTO students (id,student_no,name) VALUES (900,'S900','测试学生');
ROLLBACK;
