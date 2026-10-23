-- AI 原创输入环境自检；不读取作答、不创建目标视图，也不判题。
-- 只适用于 setup 后的固定输入；写入题改变状态后须重建或按题意恢复。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" ("name" TEXT, "ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_fixture_checks" VALUES ('attempts:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('attempts') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:learner_id:INTEGER:1:None:0|2:module_id:INTEGER:1:None:0|3:score:INTEGER:0:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('attempts:rows', COALESCE(((SELECT COUNT(*) FROM "attempts")=10), 0));
INSERT INTO "_fixture_checks" VALUES ('learners:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('learners') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0|2:cohort:TEXT:1:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('learners:rows', COALESCE(((SELECT COUNT(*) FROM "learners")=5), 0));
INSERT INTO "_fixture_checks" VALUES ('modules:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('modules') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:title:TEXT:1:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('modules:rows', COALESCE(((SELECT COUNT(*) FROM "modules")=4), 0));
INSERT INTO "_fixture_checks" VALUES ('null_scores', COALESCE(((SELECT COUNT(*) FROM attempts WHERE score IS NULL)=2), 0));
INSERT INTO "_fixture_checks" VALUES ('zero_scores', COALESCE(((SELECT COUNT(*) FROM attempts WHERE score=0)=2), 0));
INSERT INTO "_fixture_checks" VALUES ('repeat_pair', COALESCE(((SELECT COUNT(*) FROM attempts WHERE learner_id=1 AND module_id=1)=2), 0));
INSERT INTO "_fixture_checks" VALUES ('unused_modules', COALESCE(((SELECT COUNT(*) FROM modules WHERE id NOT IN (SELECT module_id FROM attempts))=2), 0));
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check)='ok'), 0));
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check)=0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'attempts' AS "table_name", 4 AS "expected_columns", 10 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "attempts";
SELECT 'learners' AS "table_name", 3 AS "expected_columns", 5 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "learners";
SELECT 'modules' AS "table_name", 2 AS "expected_columns", 4 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "modules";
DROP TABLE temp."_fixture_checks";
