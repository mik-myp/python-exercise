-- AI 原创：独立核对初始输入；不读取编号答案、不判题。
-- 写入或建索引后先重置本套独立库，再运行本初态自检。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_input_checks";
CREATE TEMP TABLE "_input_checks" ("name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1));
INSERT INTO "_input_checks" VALUES ('transfers:schema', COALESCE(((SELECT sql FROM sqlite_schema WHERE type='table' AND name='transfers') = 'CREATE TABLE "transfers" (
    "id" INTEGER PRIMARY KEY,
    "from_wallet" INTEGER NOT NULL REFERENCES "wallets"("id"),
    "to_wallet" INTEGER NOT NULL REFERENCES "wallets"("id"),
    "amount_cents" INTEGER NOT NULL CHECK ("amount_cents" > 0),
    CHECK ("from_wallet" <> "to_wallet")
)'), 0));
INSERT INTO "_input_checks" VALUES ('transfers:row_count', COALESCE(((SELECT COUNT(*) FROM "transfers") = 0), 0));
INSERT INTO "_input_checks" VALUES ('transfers:fixed_values', COALESCE((COALESCE((SELECT group_concat(record, char(30)) FROM (SELECT quote("id") || char(31) || quote("from_wallet") || char(31) || quote("to_wallet") || char(31) || quote("amount_cents") AS record FROM "transfers" ORDER BY "id")), '<empty>') = ('<empty>')), 0));
INSERT INTO "_input_checks" VALUES ('wallets:schema', COALESCE(((SELECT sql FROM sqlite_schema WHERE type='table' AND name='wallets') = 'CREATE TABLE "wallets" (
    "id" INTEGER PRIMARY KEY,
    "owner" TEXT NOT NULL,
    "balance_cents" INTEGER NOT NULL CHECK ("balance_cents" >= 0)
)'), 0));
INSERT INTO "_input_checks" VALUES ('wallets:row_count', COALESCE(((SELECT COUNT(*) FROM "wallets") = 4), 0));
INSERT INTO "_input_checks" VALUES ('wallets:fixed_values', COALESCE((COALESCE((SELECT group_concat(record, char(30)) FROM (SELECT quote("id") || char(31) || quote("owner") || char(31) || quote("balance_cents") AS record FROM "wallets" ORDER BY "id")), '<empty>') = ('1' || char(31) || '''Lin''' || char(31) || '1000' || char(30) || '2' || char(31) || '''Mei''' || char(31) || '400' || char(30) || '3' || char(31) || '''Kai''' || char(31) || '0' || char(30) || '4' || char(31) || '''Lin''' || char(31) || '1000')), 0));
INSERT INTO "_input_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%') = 2), 0));
INSERT INTO "_input_checks" VALUES ('initial_indexes', COALESCE((COALESCE((SELECT group_concat(name || ':' || COALESCE(sql, '<automatic>'), '|') FROM (SELECT name,sql FROM sqlite_schema WHERE type='index' ORDER BY name)), '<none>') = '<none>'), 0));
INSERT INTO "_input_checks" VALUES ('initial_views', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type='view') = 0), 0));
INSERT INTO "_input_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
INSERT INTO "_input_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
INSERT INTO "_input_checks" VALUES ('foreign_keys_enabled', COALESCE(((SELECT foreign_keys FROM pragma_foreign_keys) = 1), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_checks";
SELECT 'transfers' AS "table_name", 4 AS "expected_columns", 0 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "transfers";
SELECT 'wallets' AS "table_name", 3 AS "expected_columns", 4 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "wallets";
DROP TABLE temp."_input_checks";
