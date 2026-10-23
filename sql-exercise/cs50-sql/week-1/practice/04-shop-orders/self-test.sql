-- AI 原创：只检查输入库结构、数量、空值数量及完整性，不能判题。
-- 独立运行：sqlite3 -bail practice.db < self-test.sql
-- 不读取编号作答文件，也不查询任何题目的答案结果。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS temp."_fixture_checks";
CREATE TEMP TABLE "_fixture_checks" (
    "check_name" TEXT NOT NULL, "passed" INTEGER NOT NULL CHECK ("passed" = 1)
);
-- customers:structure
INSERT INTO "_fixture_checks" VALUES ('customers:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('customers')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0'), 0));
-- customers:row_count
INSERT INTO "_fixture_checks" VALUES ('customers:row_count', COALESCE(((SELECT COUNT(*) FROM "customers") = 5), 0));
-- customers.id:null_count
INSERT INTO "_fixture_checks" VALUES ('customers.id:null_count', COALESCE(((SELECT COUNT(*) FROM "customers" WHERE "id" IS NULL) = 0), 0));
-- customers.name:null_count
INSERT INTO "_fixture_checks" VALUES ('customers.name:null_count', COALESCE(((SELECT COUNT(*) FROM "customers" WHERE "name" IS NULL) = 0), 0));
-- products:structure
INSERT INTO "_fixture_checks" VALUES ('products:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('products')) = '0:id:INTEGER:0:None:1|1:name:TEXT:1:None:0|2:category:TEXT:0:None:0'), 0));
-- products:row_count
INSERT INTO "_fixture_checks" VALUES ('products:row_count', COALESCE(((SELECT COUNT(*) FROM "products") = 5), 0));
-- products.id:null_count
INSERT INTO "_fixture_checks" VALUES ('products.id:null_count', COALESCE(((SELECT COUNT(*) FROM "products" WHERE "id" IS NULL) = 0), 0));
-- products.name:null_count
INSERT INTO "_fixture_checks" VALUES ('products.name:null_count', COALESCE(((SELECT COUNT(*) FROM "products" WHERE "name" IS NULL) = 0), 0));
-- products.category:null_count
INSERT INTO "_fixture_checks" VALUES ('products.category:null_count', COALESCE(((SELECT COUNT(*) FROM "products" WHERE "category" IS NULL) = 1), 0));
-- orders:structure
INSERT INTO "_fixture_checks" VALUES ('orders:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('orders')) = '0:id:INTEGER:0:None:1|1:customer_id:INTEGER:1:None:0|2:order_date:TEXT:1:None:0|3:status:TEXT:1:None:0'), 0));
-- orders:row_count
INSERT INTO "_fixture_checks" VALUES ('orders:row_count', COALESCE(((SELECT COUNT(*) FROM "orders") = 9), 0));
-- orders.id:null_count
INSERT INTO "_fixture_checks" VALUES ('orders.id:null_count', COALESCE(((SELECT COUNT(*) FROM "orders" WHERE "id" IS NULL) = 0), 0));
-- orders.customer_id:null_count
INSERT INTO "_fixture_checks" VALUES ('orders.customer_id:null_count', COALESCE(((SELECT COUNT(*) FROM "orders" WHERE "customer_id" IS NULL) = 0), 0));
-- orders.order_date:null_count
INSERT INTO "_fixture_checks" VALUES ('orders.order_date:null_count', COALESCE(((SELECT COUNT(*) FROM "orders" WHERE "order_date" IS NULL) = 0), 0));
-- orders.status:null_count
INSERT INTO "_fixture_checks" VALUES ('orders.status:null_count', COALESCE(((SELECT COUNT(*) FROM "orders" WHERE "status" IS NULL) = 0), 0));
-- order_items:structure
INSERT INTO "_fixture_checks" VALUES ('order_items:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('order_items')) = '0:order_id:INTEGER:1:None:1|1:line_no:INTEGER:1:None:2|2:product_id:INTEGER:1:None:0|3:quantity:INTEGER:1:None:0|4:unit_price:INTEGER:1:None:0'), 0));
-- order_items:row_count
INSERT INTO "_fixture_checks" VALUES ('order_items:row_count', COALESCE(((SELECT COUNT(*) FROM "order_items") = 11), 0));
-- order_items.order_id:null_count
INSERT INTO "_fixture_checks" VALUES ('order_items.order_id:null_count', COALESCE(((SELECT COUNT(*) FROM "order_items" WHERE "order_id" IS NULL) = 0), 0));
-- order_items.line_no:null_count
INSERT INTO "_fixture_checks" VALUES ('order_items.line_no:null_count', COALESCE(((SELECT COUNT(*) FROM "order_items" WHERE "line_no" IS NULL) = 0), 0));
-- order_items.product_id:null_count
INSERT INTO "_fixture_checks" VALUES ('order_items.product_id:null_count', COALESCE(((SELECT COUNT(*) FROM "order_items" WHERE "product_id" IS NULL) = 0), 0));
-- order_items.quantity:null_count
INSERT INTO "_fixture_checks" VALUES ('order_items.quantity:null_count', COALESCE(((SELECT COUNT(*) FROM "order_items" WHERE "quantity" IS NULL) = 0), 0));
-- order_items.unit_price:null_count
INSERT INTO "_fixture_checks" VALUES ('order_items.unit_price:null_count', COALESCE(((SELECT COUNT(*) FROM "order_items" WHERE "unit_price" IS NULL) = 0), 0));
-- payments:structure
INSERT INTO "_fixture_checks" VALUES ('payments:structure', COALESCE(((SELECT group_concat(cid || ':' || name || ':' || type || ':' || "notnull" || ':' || COALESCE(dflt_value,'None') || ':' || pk, '|') FROM pragma_table_info('payments')) = '0:id:INTEGER:0:None:1|1:order_id:INTEGER:1:None:0|2:amount:INTEGER:1:None:0|3:method:TEXT:1:None:0'), 0));
-- payments:row_count
INSERT INTO "_fixture_checks" VALUES ('payments:row_count', COALESCE(((SELECT COUNT(*) FROM "payments") = 11), 0));
-- payments.id:null_count
INSERT INTO "_fixture_checks" VALUES ('payments.id:null_count', COALESCE(((SELECT COUNT(*) FROM "payments" WHERE "id" IS NULL) = 0), 0));
-- payments.order_id:null_count
INSERT INTO "_fixture_checks" VALUES ('payments.order_id:null_count', COALESCE(((SELECT COUNT(*) FROM "payments" WHERE "order_id" IS NULL) = 0), 0));
-- payments.amount:null_count
INSERT INTO "_fixture_checks" VALUES ('payments.amount:null_count', COALESCE(((SELECT COUNT(*) FROM "payments" WHERE "amount" IS NULL) = 0), 0));
-- payments.method:null_count
INSERT INTO "_fixture_checks" VALUES ('payments.method:null_count', COALESCE(((SELECT COUNT(*) FROM "payments" WHERE "method" IS NULL) = 0), 0));
-- table_count
INSERT INTO "_fixture_checks" VALUES ('table_count', COALESCE(((SELECT COUNT(*) FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%') = 5), 0));
-- integrity
INSERT INTO "_fixture_checks" VALUES ('integrity', COALESCE(((SELECT integrity_check FROM pragma_integrity_check) = 'ok'), 0));
-- foreign_keys
INSERT INTO "_fixture_checks" VALUES ('foreign_keys', COALESCE(((SELECT COUNT(*) FROM pragma_foreign_key_check) = 0), 0));
SELECT 'ok' AS "input_check", COUNT(*) AS "passed_checks" FROM "_fixture_checks";
SELECT 'customers' AS "table_name", 2 AS "expected_columns", 5 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "customers";
SELECT 'products' AS "table_name", 3 AS "expected_columns", 5 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "products";
SELECT 'orders' AS "table_name", 4 AS "expected_columns", 9 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "orders";
SELECT 'order_items' AS "table_name", 5 AS "expected_columns", 11 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "order_items";
SELECT 'payments' AS "table_name", 4 AS "expected_columns", 11 AS "expected_rows", COUNT(*) AS "actual_rows" FROM "payments";
DROP TABLE temp."_fixture_checks";
