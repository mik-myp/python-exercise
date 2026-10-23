-- AI 原创：只检查输入库结构、数量、空值数量及完整性，不能判题。
-- 独立运行：sqlite3 -bail practice.db < self-test.sql
-- 不读取编号作答文件，也不查询任何题目的答案结果。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" (
    "check_name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1)
);
-- venues:structure
INSERT INTO "_fixture_checks" VALUES ('venues:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('venues')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0|2:capacity:INTEGER:0:None:0'), 0));
-- venues:row_count
INSERT INTO "_fixture_checks" VALUES ('venues:row_count', COALESCE(((SELECT COUNT(*) FROM "venues") = 4), 0));
-- venues.id:null_count
INSERT INTO "_fixture_checks" VALUES ('venues.id:null_count', COALESCE(((SELECT COUNT(*) FROM "venues" WHERE "id" IS NULL) = 0), 0));
-- venues.name:null_count
INSERT INTO "_fixture_checks" VALUES ('venues.name:null_count', COALESCE(((SELECT COUNT(*) FROM "venues" WHERE "name" IS NULL) = 0), 0));
-- venues.capacity:null_count
INSERT INTO "_fixture_checks" VALUES ('venues.capacity:null_count', COALESCE(((SELECT COUNT(*) FROM "venues" WHERE "capacity" IS NULL) = 1), 0));
-- events:structure
INSERT INTO "_fixture_checks" VALUES ('events:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('events')) = '0:id:INTEGER:0:None:1|1:venue_id:INTEGER:1:None:0|2:title:TEXT:1:None:0|3:event_date:TEXT:1:None:0|4:status:TEXT:1:None:0'), 0));
-- events:row_count
INSERT INTO "_fixture_checks" VALUES ('events:row_count', COALESCE(((SELECT COUNT(*) FROM "events") = 8), 0));
-- events.id:null_count
INSERT INTO "_fixture_checks" VALUES ('events.id:null_count', COALESCE(((SELECT COUNT(*) FROM "events" WHERE "id" IS NULL) = 0), 0));
-- events.venue_id:null_count
INSERT INTO "_fixture_checks" VALUES ('events.venue_id:null_count', COALESCE(((SELECT COUNT(*) FROM "events" WHERE "venue_id" IS NULL) = 0), 0));
-- events.title:null_count
INSERT INTO "_fixture_checks" VALUES ('events.title:null_count', COALESCE(((SELECT COUNT(*) FROM "events" WHERE "title" IS NULL) = 0), 0));
-- events.event_date:null_count
INSERT INTO "_fixture_checks" VALUES ('events.event_date:null_count', COALESCE(((SELECT COUNT(*) FROM "events" WHERE "event_date" IS NULL) = 0), 0));
-- events.status:null_count
INSERT INTO "_fixture_checks" VALUES ('events.status:null_count', COALESCE(((SELECT COUNT(*) FROM "events" WHERE "status" IS NULL) = 0), 0));
-- participants:structure
INSERT INTO "_fixture_checks" VALUES ('participants:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('participants')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0'), 0));
-- participants:row_count
INSERT INTO "_fixture_checks" VALUES ('participants:row_count', COALESCE(((SELECT COUNT(*) FROM "participants") = 6), 0));
-- participants.id:null_count
INSERT INTO "_fixture_checks" VALUES ('participants.id:null_count', COALESCE(((SELECT COUNT(*) FROM "participants" WHERE "id" IS NULL) = 0), 0));
-- participants.name:null_count
INSERT INTO "_fixture_checks" VALUES ('participants.name:null_count', COALESCE(((SELECT COUNT(*) FROM "participants" WHERE "name" IS NULL) = 0), 0));
-- registrations:structure
INSERT INTO "_fixture_checks" VALUES ('registrations:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('registrations')) = '0:event_id:INTEGER:1:None:1|1:participant_id:INTEGER:1:None:2|2:status:TEXT:1:None:0|3:rating:INTEGER:0:None:0'), 0));
-- registrations:row_count
INSERT INTO "_fixture_checks" VALUES ('registrations:row_count', COALESCE(((SELECT COUNT(*) FROM "registrations") = 14), 0));
-- registrations.event_id:null_count
INSERT INTO "_fixture_checks" VALUES ('registrations.event_id:null_count', COALESCE(((SELECT COUNT(*) FROM "registrations" WHERE "event_id" IS NULL) = 0), 0));
-- registrations.participant_id:null_count
INSERT INTO "_fixture_checks" VALUES ('registrations.participant_id:null_count', COALESCE(((SELECT COUNT(*) FROM "registrations" WHERE "participant_id" IS NULL) = 0), 0));
-- registrations.status:null_count
INSERT INTO "_fixture_checks" VALUES ('registrations.status:null_count', COALESCE(((SELECT COUNT(*) FROM "registrations" WHERE "status" IS NULL) = 0), 0));
-- registrations.rating:null_count
INSERT INTO "_fixture_checks" VALUES ('registrations.rating:null_count', COALESCE(((SELECT COUNT(*) FROM "registrations" WHERE "rating" IS NULL) = 5), 0));
-- table_count
INSERT INTO "_fixture_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%') = 4), 0));
-- integrity
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
-- foreign_keys
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'venues' AS "table_name", 3 AS "expected_columns", 4 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "venues";
SELECT 'events' AS "table_name", 5 AS "expected_columns", 8 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "events";
SELECT 'participants' AS "table_name", 2 AS "expected_columns", 6 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "participants";
SELECT 'registrations' AS "table_name", 4 AS "expected_columns", 14 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "registrations";
DROP TABLE temp."_fixture_checks";
