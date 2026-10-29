.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 观察：组合主键列若没加 NOT NULL，SQLite 可能接受 NULL；正确设计应拒绝。末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (6,NULL,'2026-fall','enrolled');
ROLLBACK;
