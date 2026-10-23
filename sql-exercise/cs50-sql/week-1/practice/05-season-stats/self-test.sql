-- AI 原创：只检查输入库结构、数量、空值数量及完整性，不能判题。
-- 独立运行：sqlite3 -bail practice.db < self-test.sql
-- 不读取编号作答文件，也不查询任何题目的答案结果。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" (
    "check_name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1)
);
-- players:structure
INSERT INTO "_fixture_checks" VALUES ('players:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('players')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0'), 0));
-- players:row_count
INSERT INTO "_fixture_checks" VALUES ('players:row_count', COALESCE(((SELECT COUNT(*) FROM "players") = 7), 0));
-- players.id:null_count
INSERT INTO "_fixture_checks" VALUES ('players.id:null_count', COALESCE(((SELECT COUNT(*) FROM "players" WHERE "id" IS NULL) = 0), 0));
-- players.name:null_count
INSERT INTO "_fixture_checks" VALUES ('players.name:null_count', COALESCE(((SELECT COUNT(*) FROM "players" WHERE "name" IS NULL) = 0), 0));
-- performance:structure
INSERT INTO "_fixture_checks" VALUES ('performance:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('performance')) = '0:player_id:INTEGER:1:None:1|1:year:INTEGER:1:None:2|2:games:INTEGER:1:None:0|3:goals:INTEGER:1:None:0|4:assists:INTEGER:0:None:0'), 0));
-- performance:row_count
INSERT INTO "_fixture_checks" VALUES ('performance:row_count', COALESCE(((SELECT COUNT(*) FROM "performance") = 11), 0));
-- performance.player_id:null_count
INSERT INTO "_fixture_checks" VALUES ('performance.player_id:null_count', COALESCE(((SELECT COUNT(*) FROM "performance" WHERE "player_id" IS NULL) = 0), 0));
-- performance.year:null_count
INSERT INTO "_fixture_checks" VALUES ('performance.year:null_count', COALESCE(((SELECT COUNT(*) FROM "performance" WHERE "year" IS NULL) = 0), 0));
-- performance.games:null_count
INSERT INTO "_fixture_checks" VALUES ('performance.games:null_count', COALESCE(((SELECT COUNT(*) FROM "performance" WHERE "games" IS NULL) = 0), 0));
-- performance.goals:null_count
INSERT INTO "_fixture_checks" VALUES ('performance.goals:null_count', COALESCE(((SELECT COUNT(*) FROM "performance" WHERE "goals" IS NULL) = 0), 0));
-- performance.assists:null_count
INSERT INTO "_fixture_checks" VALUES ('performance.assists:null_count', COALESCE(((SELECT COUNT(*) FROM "performance" WHERE "assists" IS NULL) = 2), 0));
-- salaries:structure
INSERT INTO "_fixture_checks" VALUES ('salaries:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('salaries')) = '0:player_id:INTEGER:1:None:1|1:year:INTEGER:1:None:2|2:amount:INTEGER:0:None:0'), 0));
-- salaries:row_count
INSERT INTO "_fixture_checks" VALUES ('salaries:row_count', COALESCE(((SELECT COUNT(*) FROM "salaries") = 12), 0));
-- salaries.player_id:null_count
INSERT INTO "_fixture_checks" VALUES ('salaries.player_id:null_count', COALESCE(((SELECT COUNT(*) FROM "salaries" WHERE "player_id" IS NULL) = 0), 0));
-- salaries.year:null_count
INSERT INTO "_fixture_checks" VALUES ('salaries.year:null_count', COALESCE(((SELECT COUNT(*) FROM "salaries" WHERE "year" IS NULL) = 0), 0));
-- salaries.amount:null_count
INSERT INTO "_fixture_checks" VALUES ('salaries.amount:null_count', COALESCE(((SELECT COUNT(*) FROM "salaries" WHERE "amount" IS NULL) = 1), 0));
-- table_count
INSERT INTO "_fixture_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%') = 3), 0));
-- integrity
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
-- foreign_keys
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'players' AS "table_name", 2 AS "expected_columns", 7 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "players";
SELECT 'performance' AS "table_name", 5 AS "expected_columns", 11 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "performance";
SELECT 'salaries' AS "table_name", 3 AS "expected_columns", 12 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "salaries";
DROP TABLE temp."_fixture_checks";
