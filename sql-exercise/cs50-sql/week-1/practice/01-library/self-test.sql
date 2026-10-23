-- AI 原创：只检查输入库结构、数量、空值数量及完整性，不能判题。
-- 独立运行：sqlite3 -bail practice.db < self-test.sql
-- 不读取编号作答文件，也不查询任何题目的答案结果。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" (
    "check_name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1)
);
-- authors:structure
INSERT INTO "_fixture_checks" VALUES ('authors:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('authors')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0|2:country:TEXT:0:None:0'), 0));
-- authors:row_count
INSERT INTO "_fixture_checks" VALUES ('authors:row_count', COALESCE(((SELECT COUNT(*) FROM "authors") = 6), 0));
-- authors.id:null_count
INSERT INTO "_fixture_checks" VALUES ('authors.id:null_count', COALESCE(((SELECT COUNT(*) FROM "authors" WHERE "id" IS NULL) = 0), 0));
-- authors.name:null_count
INSERT INTO "_fixture_checks" VALUES ('authors.name:null_count', COALESCE(((SELECT COUNT(*) FROM "authors" WHERE "name" IS NULL) = 0), 0));
-- authors.country:null_count
INSERT INTO "_fixture_checks" VALUES ('authors.country:null_count', COALESCE(((SELECT COUNT(*) FROM "authors" WHERE "country" IS NULL) = 1), 0));
-- books:structure
INSERT INTO "_fixture_checks" VALUES ('books:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('books')) = '0:id:INTEGER:0:None:1|1:title:TEXT:1:None:0|2:published_year:INTEGER:0:None:0'), 0));
-- books:row_count
INSERT INTO "_fixture_checks" VALUES ('books:row_count', COALESCE(((SELECT COUNT(*) FROM "books") = 9), 0));
-- books.id:null_count
INSERT INTO "_fixture_checks" VALUES ('books.id:null_count', COALESCE(((SELECT COUNT(*) FROM "books" WHERE "id" IS NULL) = 0), 0));
-- books.title:null_count
INSERT INTO "_fixture_checks" VALUES ('books.title:null_count', COALESCE(((SELECT COUNT(*) FROM "books" WHERE "title" IS NULL) = 0), 0));
-- books.published_year:null_count
INSERT INTO "_fixture_checks" VALUES ('books.published_year:null_count', COALESCE(((SELECT COUNT(*) FROM "books" WHERE "published_year" IS NULL) = 1), 0));
-- authorship:structure
INSERT INTO "_fixture_checks" VALUES ('authorship:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('authorship')) = '0:book_id:INTEGER:1:None:1|1:author_id:INTEGER:1:None:2'), 0));
-- authorship:row_count
INSERT INTO "_fixture_checks" VALUES ('authorship:row_count', COALESCE(((SELECT COUNT(*) FROM "authorship") = 12), 0));
-- authorship.book_id:null_count
INSERT INTO "_fixture_checks" VALUES ('authorship.book_id:null_count', COALESCE(((SELECT COUNT(*) FROM "authorship" WHERE "book_id" IS NULL) = 0), 0));
-- authorship.author_id:null_count
INSERT INTO "_fixture_checks" VALUES ('authorship.author_id:null_count', COALESCE(((SELECT COUNT(*) FROM "authorship" WHERE "author_id" IS NULL) = 0), 0));
-- table_count
INSERT INTO "_fixture_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%') = 3), 0));
-- integrity
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
-- foreign_keys
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'authors' AS "table_name", 3 AS "expected_columns", 6 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "authors";
SELECT 'books' AS "table_name", 3 AS "expected_columns", 9 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "books";
SELECT 'authorship' AS "table_name", 2 AS "expected_columns", 12 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "authorship";
DROP TABLE temp."_fixture_checks";
