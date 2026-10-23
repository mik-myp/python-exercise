-- AI 原创输入自检：只检验固定环境，不读取或判定任何编号答案。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_input_assert";
CREATE TEMP TABLE "_input_assert" ("ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_input_assert" VALUES ((SELECT "integrity_check" = 'ok' FROM pragma_integrity_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 0 FROM pragma_foreign_key_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 3 FROM pragma_table_info('sale_log')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 1 FROM "sale_log"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|3|''sold''' FROM (SELECT quote("id") || '|' || quote("work_id") || '|' || quote("action") AS "signature" FROM "sale_log" ORDER BY 1)));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 4 FROM pragma_table_info('works')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 5 FROM "works"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|''River''|''2020-01-01''|0
2|''Night''|NULL|0
3|''River''|''2021-03-01''|1
4|''Stone''|''2021-12-31''|0
5|''Dawn''|''2022-01-01''|0' FROM (SELECT quote("id") || '|' || quote("title") || '|' || quote("acquired") || '|' || quote("deleted") AS "signature" FROM "works" ORDER BY 1)));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_assert";
SELECT 'sale_log' AS "table_name", COUNT(*) AS "rows" FROM "sale_log";
SELECT 'works' AS "table_name", COUNT(*) AS "rows" FROM "works";
DROP TABLE "_input_assert";
