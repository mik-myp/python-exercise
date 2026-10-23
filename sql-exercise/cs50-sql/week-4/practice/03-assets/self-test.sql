-- AI 原创输入环境自检；不读取作答、不创建目标视图，也不判题。
-- 只适用于 setup 后的固定输入；写入题改变状态后须重建或按题意恢复。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" ("name" TEXT, "ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_fixture_checks" VALUES ('assets:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('assets') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:code:TEXT:1:None:0|2:name:TEXT:1:None:0|3:category:TEXT:1:None:0|4:deleted:INTEGER:1:0:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('assets:rows', COALESCE(((SELECT COUNT(*) FROM "assets")=5), 0));
INSERT INTO "_fixture_checks" VALUES ('active', COALESCE(((SELECT COUNT(*) FROM assets WHERE deleted=0)=3), 0));
INSERT INTO "_fixture_checks" VALUES ('archived', COALESCE(((SELECT COUNT(*) FROM assets WHERE deleted=1)=2), 0));
INSERT INTO "_fixture_checks" VALUES ('media', COALESCE(((SELECT COUNT(*) FROM assets WHERE category='media')=3), 0));
INSERT INTO "_fixture_checks" VALUES ('computing', COALESCE(((SELECT COUNT(*) FROM assets WHERE category='computing')=2), 0));
INSERT INTO "_fixture_checks" VALUES ('original_code', COALESCE(((SELECT code FROM assets WHERE id=1)='EQ-A'), 0));
INSERT INTO "_fixture_checks" VALUES ('original_name', COALESCE(((SELECT name FROM assets WHERE id=2)='Tripod'), 0));
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check)='ok'), 0));
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check)=0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'assets' AS "table_name", 5 AS "expected_columns", 5 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "assets";
DROP TABLE temp."_fixture_checks";
