-- AI 原创输入自检：只检验固定环境，不读取或判定任何编号答案。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_input_assert";
CREATE TEMP TABLE "_input_assert" ("ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_input_assert" VALUES ((SELECT "integrity_check" = 'ok' FROM pragma_integrity_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 0 FROM pragma_foreign_key_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 3 FROM pragma_table_info('audit_events')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 1 FROM "audit_events"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|''loader''|''seed''' FROM (SELECT quote("id") || '|' || quote("actor") || '|' || quote("action") AS "signature" FROM "audit_events" ORDER BY 1)));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 6 FROM pragma_table_info('rides')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 6 FROM "rides"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|10|''Lin''|''Campus''|''Airport''|2500
2|11|''Lin''|''Station''|''Campus''|1200
3|10|''Lin''|''Airport''|''Campus''|2600
4|12|''Mo''|''Campus''|''Museum''|800
5|13|''Qin''|''Station''|''Airport''|2100
6|14|''Ren''|''Campus''|''Airport''|2500' FROM (SELECT quote("id") || '|' || quote("rider_id") || '|' || quote("rider_name") || '|' || quote("origin") || '|' || quote("destination") || '|' || quote("fare_cents") AS "signature" FROM "rides" ORDER BY 1)));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_assert";
SELECT 'audit_events' AS "table_name", COUNT(*) AS "rows" FROM "audit_events";
SELECT 'rides' AS "table_name", COUNT(*) AS "rows" FROM "rides";
DROP TABLE "_input_assert";
