.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：类型亲和性只是转换倾向，不强制整数；2.5 以浮点存入且通过 1～6 的范围检查。
-- 这说明"整数"语义不能只靠类型声明和范围 CHECK 保证；末尾回滚，不保留测试数据。
INSERT INTO courses ("id", "code", "title", "credits") VALUES (900,'NEW900','测试课程',2.5);
ROLLBACK;
