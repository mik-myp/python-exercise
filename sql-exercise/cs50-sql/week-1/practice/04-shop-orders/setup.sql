-- AI 原创练习的固定表与数据脚手架，不是待作答的设计题。
-- 警告：重置此题组同名表及数据；请只在本题组独立 practice.db 中运行。
-- 不会修改任何 .sql 作答文件。
PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS "payments";
DROP TABLE IF EXISTS "order_items";
DROP TABLE IF EXISTS "orders";
DROP TABLE IF EXISTS "products";
DROP TABLE IF EXISTS "customers";

CREATE TABLE "customers" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL
);
INSERT INTO "customers" VALUES
    (1, 'Jamie Fox'),
    (2, 'Kai Lin'),
    (3, 'Jamie Fox'),
    (4, 'Lena Wu'),
    (5, 'Mo Ray');

CREATE TABLE "products" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL, "category" TEXT
);
INSERT INTO "products" VALUES
    (1, 'Tea', 'Drink'),
    (2, 'Mug', 'Home'),
    (3, 'Tea', 'Gift'),
    (4, 'Tote', NULL),
    (5, 'Pen', 'Stationery');

CREATE TABLE "orders" (
    "id" INTEGER PRIMARY KEY, "customer_id" INTEGER NOT NULL REFERENCES "customers"("id"),
    "order_date" TEXT NOT NULL,
    "status" TEXT NOT NULL CHECK ("status" IN ('paid', 'pending', 'cancelled'))
);
INSERT INTO "orders" VALUES
    (1, 1, '2026-07-01', 'paid'),
    (2, 1, '2026-07-03', 'paid'),
    (3, 2, '2026-07-04', 'cancelled'),
    (4, 3, '2026-07-05', 'paid'),
    (5, 2, '2026-07-31', 'paid'),
    (6, 4, '2026-08-01', 'paid'),
    (7, 4, '2026-06-30', 'paid'),
    (8, 1, '2026-07-20', 'pending'),
    (9, 2, '2026-07-10', 'paid');

CREATE TABLE "order_items" (
    "order_id" INTEGER NOT NULL REFERENCES "orders"("id"), "line_no" INTEGER NOT NULL,
    "product_id" INTEGER NOT NULL REFERENCES "products"("id"),
    "quantity" INTEGER NOT NULL CHECK ("quantity" > 0),
    "unit_price" INTEGER NOT NULL CHECK ("unit_price" >= 0),
    PRIMARY KEY ("order_id", "line_no")
);
INSERT INTO "order_items" VALUES
    (1, 1, 1, 2, 10),
    (1, 2, 2, 1, 20),
    (2, 1, 1, 1, 10),
    (2, 2, 4, 2, 15),
    (3, 1, 3, 10, 5),
    (4, 1, 3, 4, 10),
    (4, 2, 1, 1, 10),
    (5, 1, 2, 2, 20),
    (6, 1, 1, 1, 12),
    (7, 1, 4, 1, 15),
    (8, 1, 2, 1, 20);

CREATE TABLE "payments" (
    "id" INTEGER PRIMARY KEY, "order_id" INTEGER NOT NULL REFERENCES "orders"("id"),
    "amount" INTEGER NOT NULL CHECK ("amount" >= 0), "method" TEXT NOT NULL
);
INSERT INTO "payments" VALUES
    (1, 1, 20, 'card'),
    (2, 1, 20, 'cash'),
    (3, 2, 40, 'card'),
    (4, 4, 30, 'card'),
    (5, 5, 20, 'cash'),
    (6, 5, 25, 'card'),
    (7, 6, 12, 'card'),
    (8, 3, 50, 'card'),
    (9, 8, 5, 'card'),
    (10, 7, 15, 'card'),
    (11, 9, 5, 'cash');

COMMIT;
