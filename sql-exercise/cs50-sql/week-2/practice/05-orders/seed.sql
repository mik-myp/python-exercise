-- 固定的合法数据，由人工智能拟定；请先完成建表，并只在新空库中导入一次。
-- 本文件是数据脚手架，不是本周的写入作业，也不包含建表语句。
INSERT INTO "customers" ("id", "name", "email") VALUES
(1, '林青', 'lin.shop@example.test'),
(2, '林青', NULL),
(3, '许澄', NULL),
(4, '沈禾', 'shen@example.test');
INSERT INTO "customers" ("id", "name") VALUES (5, '陆遥');
INSERT INTO "products" ("id", "sku", "name", "price_cents") VALUES
(1, 'P001', '笔记本', 1500),
(2, 'P002', '铅笔', 300),
(3, 'P003', '帆布袋', 2500),
(4, 'P004', '书签', 0),
(5, 'P005', '水杯', 2000),
(6, 'P006', '夹子', 100);
INSERT INTO "orders" ("id", "order_no", "customer_id", "status", "note") VALUES
(1, 'O001', 1, 'paid', '活动成交价'),
(2, 'O002', 2, 'paid', NULL),
(4, 'O004', 3, 'paid', '含免费赠品'),
(5, 'O005', 4, 'cancelled', NULL),
(6, 'O006', 3, 'paid', '尚未录入明细');
INSERT INTO "orders" ("id", "order_no", "customer_id") VALUES (3, 'O003', 1);
INSERT INTO "order_items" ("order_id", "product_id", "quantity", "unit_price_cents") VALUES
(1, 1, 2, 1200), (1, 2, 2, 300),
(2, 3, 1, 2500), (2, 2, 1, 500),
(3, 4, 1, 0),
(4, 2, 3, 300), (4, 4, 2, 0),
(5, 1, 1, 1500);
INSERT INTO "order_items" ("order_id", "product_id", "unit_price_cents") VALUES (3, 5, 2000);
