-- AI 原创输入环境自检；不读取作答、不创建目标视图，也不判题。
-- 只适用于 setup 后的固定输入；写入题改变状态后须重建或按题意恢复。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" ("name" TEXT, "ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_fixture_checks" VALUES ('clinicians:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('clinicians') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0|2:specialty:TEXT:1:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('clinicians:rows', COALESCE(((SELECT COUNT(*) FROM "clinicians")=3), 0));
INSERT INTO "_fixture_checks" VALUES ('patients:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('patients') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0|2:phone:TEXT:0:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('patients:rows', COALESCE(((SELECT COUNT(*) FROM "patients")=5), 0));
INSERT INTO "_fixture_checks" VALUES ('visits:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('visits') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:patient_id:INTEGER:1:None:0|2:clinician_id:INTEGER:1:None:0|3:visited_on:TEXT:1:None:0|4:fee_cents:INTEGER:1:None:0|5:status:TEXT:1:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('visits:rows', COALESCE(((SELECT COUNT(*) FROM "visits")=8), 0));
INSERT INTO "_fixture_checks" VALUES ('missing_phones', COALESCE(((SELECT COUNT(*) FROM patients WHERE phone IS NULL)=2), 0));
INSERT INTO "_fixture_checks" VALUES ('same_names', COALESCE(((SELECT COUNT(*) FROM patients WHERE name='Lin')=2), 0));
INSERT INTO "_fixture_checks" VALUES ('zero_fees', COALESCE(((SELECT COUNT(*) FROM visits WHERE fee_cents=0)=1), 0));
INSERT INTO "_fixture_checks" VALUES ('original_status', COALESCE(((SELECT status FROM visits WHERE id=8)='booked'), 0));
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check)='ok'), 0));
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check)=0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'clinicians' AS "table_name", 3 AS "expected_columns", 3 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "clinicians";
SELECT 'patients' AS "table_name", 3 AS "expected_columns", 5 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "patients";
SELECT 'visits' AS "table_name", 6 AS "expected_columns", 8 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "visits";
DROP TABLE temp."_fixture_checks";
