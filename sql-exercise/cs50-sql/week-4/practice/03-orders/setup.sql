-- AI 原创固定输入；重置本套视图和基础表，不改动作答文件。
PRAGMA foreign_keys = ON;
DROP VIEW IF EXISTS temp."needs_attention";
DROP VIEW IF EXISTS "overpaid_orders";
DROP VIEW IF EXISTS "region_summary";
DROP VIEW IF EXISTS "balances";
DROP VIEW IF EXISTS "paid_totals";
DROP VIEW IF EXISTS "order_totals";
DROP TABLE IF EXISTS "payments";
DROP TABLE IF EXISTS "order_lines";
DROP TABLE IF EXISTS "orders";
CREATE TABLE "orders" (
    "id" INTEGER PRIMARY KEY, "customer" TEXT NOT NULL, "region" TEXT NOT NULL,
    "status" TEXT NOT NULL CHECK ("status" IN ('placed', 'cancelled'))
);
CREATE TABLE "order_lines" (
    "id" INTEGER PRIMARY KEY,
    "order_id" INTEGER NOT NULL REFERENCES "orders"("id"),
    "units" INTEGER NOT NULL CHECK ("units" > 0),
    "unit_price_cents" INTEGER NOT NULL CHECK ("unit_price_cents" >= 0)
);
CREATE TABLE "payments" (
    "id" INTEGER PRIMARY KEY,
    "order_id" INTEGER NOT NULL REFERENCES "orders"("id"),
    "amount_cents" INTEGER NOT NULL CHECK ("amount_cents" >= 0),
    "state" TEXT NOT NULL CHECK ("state" IN ('paid', 'failed'))
);
INSERT INTO "orders" VALUES
(1,'Alex','east','placed'),(2,'Alex','east','placed'),(3,'Bo','west','cancelled'),
(4,'Cy','west','placed'),(5,'Di','east','placed'),(6,'Eva','north','placed');
INSERT INTO "order_lines" VALUES
(1,1,2,100),(2,1,1,300),(3,2,1,500),(4,3,2,200),
(5,4,1,100),(6,4,2,150),(7,5,1,0),(8,6,1,200);
INSERT INTO "payments" VALUES
(1,1,200,'paid'),(2,1,300,'paid'),(3,1,500,'failed'),(4,2,200,'paid'),
(5,3,400,'paid'),(6,4,500,'failed'),(7,4,400,'paid'),(8,6,250,'paid');
