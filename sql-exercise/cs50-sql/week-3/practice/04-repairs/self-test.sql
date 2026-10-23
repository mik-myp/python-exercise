-- AI 生成的输入环境自检；在 setup 后、作答前独立运行，不判学生答案。
-- 只创建并删除 TEMP 检查表，不重置或修改主库数据。检查失败时 -bail 停止。
PRAGMA foreign_keys = ON;
CREATE TEMP TABLE "_input_checks" ("label" TEXT, "passed" INTEGER NOT NULL CHECK ("passed" = 1));
INSERT INTO "_input_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%') = 2), 0));
INSERT INTO "_input_checks" VALUES ('no_student_triggers', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type = 'trigger') = 0), 0));
INSERT INTO "_input_checks" VALUES ('audit:rows', COALESCE(((SELECT COALESCE(group_concat("_row", '|'), '') FROM (SELECT quote("id") || '~' || quote("ticket_id") || '~' || quote("action") || '~' || quote("old_status") || '~' || quote("new_status") AS "_row" FROM "audit" ORDER BY "id", "ticket_id", "action", "old_status", "new_status")) = ''), 0));
INSERT INTO "_input_checks" VALUES ('audit:columns', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value, '<none>') || ':' || pk, '|') FROM pragma_table_info('audit')) = '0:id:INTEGER:0:<none>:1|1:ticket_id:INTEGER:1:<none>:0|2:action:TEXT:1:<none>:0|3:old_status:TEXT:0:<none>:0|4:new_status:TEXT:0:<none>:0'), 0));
INSERT INTO "_input_checks" VALUES ('audit:foreign_key_actions', COALESCE(((SELECT COALESCE(group_concat(id || ':' || seq || ':' || "table" || ':' || "from" || ':' || "to" || ':' || on_update || ':' || on_delete || ':' || match, '|'), '') FROM pragma_foreign_key_list('audit')) = ''), 0));
INSERT INTO "_input_checks" VALUES ('tickets:rows', COALESCE(((SELECT COALESCE(group_concat("_row", '|'), '') FROM (SELECT quote("id") || '~' || quote("title") || '~' || quote("status") || '~' || quote("deleted") AS "_row" FROM "tickets" ORDER BY "id", "title", "status", "deleted")) = '1~''修理门锁''~''open''~0|2~''更换灯泡''~''closed''~0|3~''检查水管''~''open''~0'), 0));
INSERT INTO "_input_checks" VALUES ('tickets:columns', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value, '<none>') || ':' || pk, '|') FROM pragma_table_info('tickets')) = '0:id:INTEGER:0:<none>:1|1:title:TEXT:1:<none>:0|2:status:TEXT:1:<none>:0|3:deleted:INTEGER:1:0:0'), 0));
INSERT INTO "_input_checks" VALUES ('tickets:foreign_key_actions', COALESCE(((SELECT COALESCE(group_concat(id || ':' || seq || ':' || "table" || ':' || "from" || ':' || "to" || ':' || on_update || ':' || on_delete || ':' || match, '|'), '') FROM pragma_foreign_key_list('tickets')) = ''), 0));
INSERT INTO "_input_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
INSERT INTO "_input_checks" VALUES ('foreign_key_check', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_input_checks";
DROP TABLE temp."_input_checks";
