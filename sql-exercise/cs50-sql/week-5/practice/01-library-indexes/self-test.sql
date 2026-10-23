-- AI 原创：独立核对初始输入；不读取编号答案、不判题。
-- 写入或建索引后先重置本套独立库，再运行本初态自检。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_input_checks";
CREATE TEMP TABLE "_input_checks" ("name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1));
INSERT INTO "_input_checks" VALUES ('books:schema', COALESCE(((SELECT sql FROM sqlite_schema WHERE type='table' AND name='books') = 'CREATE TABLE "books" (
    "id" INTEGER PRIMARY KEY,
    "title" TEXT NOT NULL,
    "topic" TEXT NOT NULL,
    "published_year" INTEGER NOT NULL,
    "available" INTEGER NOT NULL CHECK ("available" IN (0, 1)),
    "shelf" TEXT NOT NULL
)'), 0));
INSERT INTO "_input_checks" VALUES ('books:row_count', COALESCE(((SELECT COUNT(*) FROM "books") = 16), 0));
INSERT INTO "_input_checks" VALUES ('books:fixed_values', COALESCE((COALESCE((SELECT group_concat(record, char(30)) FROM (SELECT quote("id") || char(31) || quote("title") || char(31) || quote("topic") || char(31) || quote("published_year") || char(31) || quote("available") || char(31) || quote("shelf") AS record FROM "books" ORDER BY "id")), '<empty>') = ('1' || char(31) || '''SQL Patterns''' || char(31) || '''SQL''' || char(31) || '2024' || char(31) || '1' || char(31) || '''A1''' || char(30) || '2' || char(31) || '''Python Basics''' || char(31) || '''Python''' || char(31) || '2022' || char(31) || '1' || char(31) || '''A2''' || char(30) || '3' || char(31) || '''SQL Patterns''' || char(31) || '''SQL''' || char(31) || '2020' || char(31) || '0' || char(31) || '''A1''' || char(30) || '4' || char(31) || '''Data Stories''' || char(31) || '''SQL''' || char(31) || '2023' || char(31) || '1' || char(31) || '''B1''' || char(30) || '5' || char(31) || '''Web Forms''' || char(31) || '''Web''' || char(31) || '2021' || char(31) || '1' || char(31) || '''C1''' || char(30) || '6' || char(31) || '''Python Basics''' || char(31) || '''Python''' || char(31) || '2025' || char(31) || '0' || char(31) || '''A2''' || char(30) || '7' || char(31) || '''Index Notes''' || char(31) || '''SQL''' || char(31) || '2025' || char(31) || '1' || char(31) || '''B1''' || char(30) || '8' || char(31) || '''Island Maps''' || char(31) || '''Geography''' || char(31) || '2018' || char(31) || '1' || char(31) || '''D1''' || char(30) || '9' || char(31) || '''Query Atlas''' || char(31) || '''SQL''' || char(31) || '2026' || char(31) || '0' || char(31) || '''B2''' || char(30) || '10' || char(31) || '''API Journeys''' || char(31) || '''Web''' || char(31) || '2024' || char(31) || '1' || char(31) || '''C2''' || char(30) || '11' || char(31) || '''Index Notes''' || char(31) || '''SQL''' || char(31) || '2021' || char(31) || '0' || char(31) || '''B2''' || char(30) || '12' || char(31) || '''Bird Census''' || char(31) || '''Biology''' || char(31) || '2019' || char(31) || '1' || char(31) || '''D2''' || char(30) || '13' || char(31) || '''Garden Math''' || char(31) || '''Math''' || char(31) || '2020' || char(31) || '1' || char(31) || '''E1''' || char(30) || '14' || char(31) || '''Query Atlas''' || char(31) || '''SQL''' || char(31) || '2023' || char(31) || '1' || char(31) || '''B1''' || char(30) || '15' || char(31) || '''Night Sky''' || char(31) || '''Science''' || char(31) || '2022' || char(31) || '1' || char(31) || '''E2''' || char(30) || '16' || char(31) || '''Paper Trails''' || char(31) || '''History''' || char(31) || '2015' || char(31) || '0' || char(31) || '''F1''')), 0));
INSERT INTO "_input_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%') = 1), 0));
INSERT INTO "_input_checks" VALUES ('initial_indexes', COALESCE((COALESCE((SELECT group_concat(name || ':' || COALESCE(sql, '<automatic>'), '|') FROM (SELECT name,sql FROM sqlite_schema WHERE type='index' ORDER BY name)), '<none>') = '<none>'), 0));
INSERT INTO "_input_checks" VALUES ('initial_views', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type='view') = 0), 0));
INSERT INTO "_input_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
INSERT INTO "_input_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
INSERT INTO "_input_checks" VALUES ('foreign_keys_enabled', COALESCE(((SELECT foreign_keys FROM pragma_foreign_keys) = 1), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_checks";
SELECT 'books' AS "table_name", 6 AS "expected_columns", 16 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "books";
DROP TABLE temp."_input_checks";
