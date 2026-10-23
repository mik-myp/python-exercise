-- AI 原创输入自检：只检验固定环境，不读取或判定任何编号答案。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_input_assert";
CREATE TEMP TABLE "_input_assert" ("ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_input_assert" VALUES ((SELECT "integrity_check" = 'ok' FROM pragma_integrity_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 0 FROM pragma_foreign_key_check));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 2 FROM pragma_table_info('cards')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 4 FROM "cards"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|''Card A''
2|''Card B''
3|''Card C''
4|''Unused''' FROM (SELECT quote("id") || '|' || quote("label") AS "signature" FROM "cards" ORDER BY 1)));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 3 FROM pragma_table_info('stations')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 3 FROM "stations"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '1|''North''|''red''
2|''Central''|''red''
3|''Harbor''|''blue''' FROM (SELECT quote("id") || '|' || quote("name") || '|' || quote("line") AS "signature" FROM "stations" ORDER BY 1)));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 6 FROM pragma_table_info('swipes')));
INSERT INTO "_input_assert" VALUES ((SELECT COUNT(*) = 10 FROM "swipes"));
INSERT INTO "_input_assert" VALUES ((SELECT group_concat("signature", char(10)) = '10|1|1|''enter''|''2026-09-30 23:59:59''|-240
1|1|NULL|''deposit''|''2026-10-01 00:00:00''|1000
2|1|1|''enter''|''2026-10-02 08:00:00''|-240
3|1|2|''exit''|''2026-10-02 08:30:00''|-60
4|2|NULL|''deposit''|''2026-10-03 09:00:00''|500
5|2|1|''enter''|''2026-10-03 10:00:00''|-240
6|3|NULL|''deposit''|''2026-10-04 09:00:00''|100
7|3|3|''enter''|''2026-10-04 10:00:00''|-240
8|1|NULL|''deposit''|''2026-11-01 00:00:00''|250
9|2|2|''exit''|''2026-10-31 23:59:59''|-60' FROM (SELECT quote("id") || '|' || quote("card_id") || '|' || quote("station_id") || '|' || quote("kind") || '|' || quote("occurred_at") || '|' || quote("amount_cents") AS "signature" FROM "swipes" ORDER BY 1)));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_assert";
SELECT 'cards' AS "table_name", COUNT(*) AS "rows" FROM "cards";
SELECT 'stations' AS "table_name", COUNT(*) AS "rows" FROM "stations";
SELECT 'swipes' AS "table_name", COUNT(*) AS "rows" FROM "swipes";
DROP TABLE "_input_assert";
