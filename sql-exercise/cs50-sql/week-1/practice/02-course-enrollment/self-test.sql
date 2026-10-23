-- AI 原创：只检查输入库结构、数量、空值数量及完整性，不能判题。
-- 独立运行：sqlite3 -bail practice.db < self-test.sql
-- 不读取编号作答文件，也不查询任何题目的答案结果。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" (
    "check_name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1)
);
-- students:structure
INSERT INTO "_fixture_checks" VALUES ('students:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('students')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0'), 0));
-- students:row_count
INSERT INTO "_fixture_checks" VALUES ('students:row_count', COALESCE(((SELECT COUNT(*) FROM "students") = 7), 0));
-- students.id:null_count
INSERT INTO "_fixture_checks" VALUES ('students.id:null_count', COALESCE(((SELECT COUNT(*) FROM "students" WHERE "id" IS NULL) = 0), 0));
-- students.name:null_count
INSERT INTO "_fixture_checks" VALUES ('students.name:null_count', COALESCE(((SELECT COUNT(*) FROM "students" WHERE "name" IS NULL) = 0), 0));
-- courses:structure
INSERT INTO "_fixture_checks" VALUES ('courses:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('courses')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0'), 0));
-- courses:row_count
INSERT INTO "_fixture_checks" VALUES ('courses:row_count', COALESCE(((SELECT COUNT(*) FROM "courses") = 4), 0));
-- courses.id:null_count
INSERT INTO "_fixture_checks" VALUES ('courses.id:null_count', COALESCE(((SELECT COUNT(*) FROM "courses" WHERE "id" IS NULL) = 0), 0));
-- courses.name:null_count
INSERT INTO "_fixture_checks" VALUES ('courses.name:null_count', COALESCE(((SELECT COUNT(*) FROM "courses" WHERE "name" IS NULL) = 0), 0));
-- enrollments:structure
INSERT INTO "_fixture_checks" VALUES ('enrollments:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('enrollments')) = '0:student_id:INTEGER:1:None:1|1:course_id:INTEGER:1:None:2|2:term:TEXT:1:None:3|3:status:TEXT:1:None:0|4:grade:INTEGER:0:None:0'), 0));
-- enrollments:row_count
INSERT INTO "_fixture_checks" VALUES ('enrollments:row_count', COALESCE(((SELECT COUNT(*) FROM "enrollments") = 16), 0));
-- enrollments.student_id:null_count
INSERT INTO "_fixture_checks" VALUES ('enrollments.student_id:null_count', COALESCE(((SELECT COUNT(*) FROM "enrollments" WHERE "student_id" IS NULL) = 0), 0));
-- enrollments.course_id:null_count
INSERT INTO "_fixture_checks" VALUES ('enrollments.course_id:null_count', COALESCE(((SELECT COUNT(*) FROM "enrollments" WHERE "course_id" IS NULL) = 0), 0));
-- enrollments.term:null_count
INSERT INTO "_fixture_checks" VALUES ('enrollments.term:null_count', COALESCE(((SELECT COUNT(*) FROM "enrollments" WHERE "term" IS NULL) = 0), 0));
-- enrollments.status:null_count
INSERT INTO "_fixture_checks" VALUES ('enrollments.status:null_count', COALESCE(((SELECT COUNT(*) FROM "enrollments" WHERE "status" IS NULL) = 0), 0));
-- enrollments.grade:null_count
INSERT INTO "_fixture_checks" VALUES ('enrollments.grade:null_count', COALESCE(((SELECT COUNT(*) FROM "enrollments" WHERE "grade" IS NULL) = 4), 0));
-- table_count
INSERT INTO "_fixture_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%') = 3), 0));
-- integrity
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
-- foreign_keys
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'students' AS "table_name", 2 AS "expected_columns", 7 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "students";
SELECT 'courses' AS "table_name", 2 AS "expected_columns", 4 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "courses";
SELECT 'enrollments' AS "table_name", 5 AS "expected_columns", 16 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "enrollments";
DROP TABLE temp."_fixture_checks";
