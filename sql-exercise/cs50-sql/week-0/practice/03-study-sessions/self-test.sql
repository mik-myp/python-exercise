-- AI 原创：只检查输入库；不能判题，也不检查 1.sql～8.sql 的答案。
-- 可独立运行：sqlite3 -bail practice.db < self-test.sql
-- 下列 PRAGMA、临时表和断言是现成检查脚手架，不是本周作答知识要求。
-- 只创建连接内 TEMP 表，结束后自动消失，不修改练习输入表。
-- 成功输出包含 integrity_ok、schema_ok、row_count_ok，全部 ok=1；
-- expected/actual 仅为输入表列数与行数，不是任何题目的查询结果。
.headers on
.mode column
DROP TABLE IF EXISTS temp._input_checks;
CREATE TEMP TABLE _input_checks (check_name TEXT NOT NULL, expected INTEGER NOT NULL, actual INTEGER NOT NULL, ok INTEGER NOT NULL CHECK (ok = 1));
INSERT INTO _input_checks SELECT 'integrity_ok', 1, CASE WHEN integrity_check = 'ok' THEN 1 ELSE 0 END, CASE WHEN integrity_check = 'ok' THEN 1 ELSE 0 END FROM pragma_integrity_check;
INSERT INTO _input_checks SELECT 'schema_ok', 8, COUNT(*), CASE WHEN COUNT(*) = 8 AND group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || pk || ':' || COALESCE(dflt_value, '<none>'), '|') = '0:id:INTEGER:1:1:<none>|1:learner:TEXT:1:0:<none>|2:topic:TEXT:1:0:<none>|3:study_date:TEXT:1:0:<none>|4:planned_minutes:INTEGER:1:0:<none>|5:actual_minutes:INTEGER:0:0:<none>|6:pages_read:INTEGER:0:0:<none>|7:quality:REAL:0:0:<none>' THEN 1 ELSE 0 END FROM pragma_table_info('sessions');
INSERT INTO _input_checks SELECT 'row_count_ok', 16, COUNT(*), CASE WHEN COUNT(*) = 16 THEN 1 ELSE 0 END FROM "sessions";
SELECT check_name, expected, actual, ok FROM _input_checks ORDER BY rowid;
DROP TABLE temp._input_checks;
