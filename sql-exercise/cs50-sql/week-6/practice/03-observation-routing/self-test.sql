-- AI 原创输入自检：只检验固定环境，不读取或判定任何编号答案。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_input_assert";
CREATE TEMP TABLE "_input_assert" ("ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_input_assert" VALUES ((SELECT "integrity_check" = 'ok' FROM pragma_integrity_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 0 FROM pragma_foreign_key_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 6 FROM pragma_table_info('readings')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 8 FROM "readings"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|''2026-10-01 00:00:00.000''|0|0|''A''|125
2|''2026-10-01 00:10:00.000''|0|499|''B''|126
3|''2026-10-01 00:20:00.000''|0|500|''C''|127
4|''2026-10-01 00:30:00.000''|0|999|''A''|128
5|''2026-10-01 07:59:59.999''|7|1000|''B''|129
6|''2026-10-01 08:00:00.000''|8|1499|''C''|130
7|''2026-10-01 16:00:00.000''|16|600|''A''|131
8|''2026-10-01 23:59:59.999''|23|1200|''B''|132' FROM (SELECT quote("id") || '|' || quote("observed_at") || '|' || quote("hour") || '|' || quote("hash_value") || '|' || quote("random_boat") || '|' || quote("temperature_tenths") AS "signature" FROM "readings" ORDER BY 1)));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 3 FROM pragma_table_info('replica_readings')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 6 FROM "replica_readings"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|''2026-10-01 00:00:00.000''|125
2|''2026-10-01 00:10:00.000''|126
3|''2026-10-01 00:20:00.000''|127
4|''2026-10-01 00:30:00.000''|128
5|''2026-10-01 07:59:59.999''|129
6|''2026-10-01 08:00:00.000''|130' FROM (SELECT quote("id") || '|' || quote("observed_at") || '|' || quote("temperature_tenths") AS "signature" FROM "replica_readings" ORDER BY 1)));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_assert";
SELECT 'readings' AS "table_name", COUNT(*) AS "rows" FROM "readings";
SELECT 'replica_readings' AS "table_name", COUNT(*) AS "rows" FROM "replica_readings";
DROP TABLE "_input_assert";
