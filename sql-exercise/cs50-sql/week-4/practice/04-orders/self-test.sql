-- AI 原创输入环境自检；不读取作答、不创建目标视图，也不判题。
-- 只适用于 setup 后的固定输入；写入题改变状态后须重建或按题意恢复。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" ("name" TEXT, "ok" INTEGER NOT NULL CHECK ("ok" = 1));
INSERT INTO "_fixture_checks" VALUES ('order_lines:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('order_lines') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:order_id:INTEGER:1:None:0|2:units:INTEGER:1:None:0|3:unit_price_cents:INTEGER:1:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('order_lines:rows', COALESCE(((SELECT COUNT(*) FROM "order_lines")=8), 0));
INSERT INTO "_fixture_checks" VALUES ('orders:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('orders') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:customer:TEXT:1:None:0|2:region:TEXT:1:None:0|3:status:TEXT:1:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('orders:rows', COALESCE(((SELECT COUNT(*) FROM "orders")=6), 0));
INSERT INTO "_fixture_checks" VALUES ('payments:schema', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM (SELECT * FROM pragma_table_info('payments') ORDER BY cid)) = '0:id:INTEGER:0:None:1|1:order_id:INTEGER:1:None:0|2:amount_cents:INTEGER:1:None:0|3:state:TEXT:1:None:0'), 0));
INSERT INTO "_fixture_checks" VALUES ('payments:rows', COALESCE(((SELECT COUNT(*) FROM "payments")=8), 0));
INSERT INTO "_fixture_checks" VALUES ('failed', COALESCE(((SELECT COUNT(*) FROM payments WHERE state='failed')=2), 0));
INSERT INTO "_fixture_checks" VALUES ('zero_price', COALESCE(((SELECT COUNT(*) FROM order_lines WHERE unit_price_cents=0)=1), 0));
INSERT INTO "_fixture_checks" VALUES ('cancelled', COALESCE(((SELECT COUNT(*) FROM orders WHERE status='cancelled')=1), 0));
INSERT INTO "_fixture_checks" VALUES ('repeated_payments', COALESCE(((SELECT COUNT(*) FROM payments WHERE order_id=1)=3), 0));
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check)='ok'), 0));
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check)=0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'order_lines' AS "table_name", 4 AS "expected_columns", 8 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "order_lines";
SELECT 'orders' AS "table_name", 4 AS "expected_columns", 6 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "orders";
SELECT 'payments' AS "table_name", 4 AS "expected_columns", 8 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "payments";
DROP TABLE temp."_fixture_checks";
