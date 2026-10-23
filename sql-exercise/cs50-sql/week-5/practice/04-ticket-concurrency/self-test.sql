-- AI 原创：独立核对初始输入；不读取编号答案、不判题。
-- 写入或建索引后先重置本套独立库，再运行本初态自检。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_input_checks";
CREATE TEMP TABLE "_input_checks" ("name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1));
INSERT INTO "_input_checks" VALUES ('bookings:schema', COALESCE(((SELECT sql FROM sqlite_schema WHERE type='table' AND name='bookings') = 'CREATE TABLE "bookings" (
    "id" INTEGER PRIMARY KEY,
    "inventory_id" INTEGER NOT NULL REFERENCES "inventory"("id"),
    "buyer" TEXT NOT NULL,
    "quantity" INTEGER NOT NULL CHECK ("quantity" > 0)
)'), 0));
INSERT INTO "_input_checks" VALUES ('bookings:row_count', COALESCE(((SELECT COUNT(*) FROM "bookings") = 0), 0));
INSERT INTO "_input_checks" VALUES ('bookings:fixed_values', COALESCE((COALESCE((SELECT group_concat(record, char(30)) FROM (SELECT quote("id") || char(31) || quote("inventory_id") || char(31) || quote("buyer") || char(31) || quote("quantity") AS record FROM "bookings" ORDER BY "id")), '<empty>') = ('<empty>')), 0));
INSERT INTO "_input_checks" VALUES ('inventory:schema', COALESCE(((SELECT sql FROM sqlite_schema WHERE type='table' AND name='inventory') = 'CREATE TABLE "inventory" (
    "id" INTEGER PRIMARY KEY,
    "event_name" TEXT NOT NULL,
    "remaining" INTEGER NOT NULL CHECK ("remaining" >= 0)
)'), 0));
INSERT INTO "_input_checks" VALUES ('inventory:row_count', COALESCE(((SELECT COUNT(*) FROM "inventory") = 2), 0));
INSERT INTO "_input_checks" VALUES ('inventory:fixed_values', COALESCE((COALESCE((SELECT group_concat(record, char(30)) FROM (SELECT quote("id") || char(31) || quote("event_name") || char(31) || quote("remaining") AS record FROM "inventory" ORDER BY "id")), '<empty>') = ('1' || char(31) || '''SQL Night''' || char(31) || '1' || char(30) || '2' || char(31) || '''Python Day''' || char(31) || '3')), 0));
INSERT INTO "_input_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%') = 2), 0));
INSERT INTO "_input_checks" VALUES ('initial_indexes', COALESCE((COALESCE((SELECT group_concat(name || ':' || COALESCE(sql, '<automatic>'), '|') FROM (SELECT name,sql FROM sqlite_schema WHERE type='index' ORDER BY name)), '<none>') = '<none>'), 0));
INSERT INTO "_input_checks" VALUES ('initial_views', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type='view') = 0), 0));
INSERT INTO "_input_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
INSERT INTO "_input_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
INSERT INTO "_input_checks" VALUES ('foreign_keys_enabled', COALESCE(((SELECT foreign_keys FROM pragma_foreign_keys) = 1), 0));
INSERT INTO "_input_checks" VALUES ('rollback_journal', COALESCE(((SELECT journal_mode FROM pragma_journal_mode) = 'delete'), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_checks";
SELECT 'bookings' AS "table_name", 4 AS "expected_columns", 0 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "bookings";
SELECT 'inventory' AS "table_name", 3 AS "expected_columns", 2 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "inventory";
DROP TABLE temp."_input_checks";
