-- AI 原创固定脚手架；仅在本套可丢弃数据库运行。单位：价格为分。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS "sale_lines";
DROP TABLE IF EXISTS "incoming";
DROP TABLE IF EXISTS "products";
CREATE TABLE "products" (
    "id" INTEGER PRIMARY KEY,
    "sku" TEXT NOT NULL UNIQUE,
    "name" TEXT NOT NULL,
    "price" INTEGER NOT NULL CHECK ("price" > 0),
    "stock" INTEGER NOT NULL DEFAULT 0 CHECK ("stock" >= 0),
    "retired" INTEGER NOT NULL DEFAULT 0 CHECK ("retired" IN (0, 1))
);
CREATE TABLE "incoming" (
    "sku" TEXT PRIMARY KEY,
    "name" TEXT NOT NULL,
    "price" INTEGER NOT NULL,
    "stock" INTEGER NOT NULL
);
CREATE TABLE "sale_lines" (
    "id" INTEGER PRIMARY KEY,
    "product_id" INTEGER NOT NULL REFERENCES "products" ("id"),
    "quantity" INTEGER NOT NULL CHECK ("quantity" > 0)
);
INSERT INTO "products" ("id", "sku", "name", "price", "stock", "retired") VALUES
    (1, 'PEN', '签字笔', 200, 10, 0),
    (2, 'BOOK', '练习本', 500, 8, 0),
    (3, 'BAG', '文件袋', 300, 0, 0),
    (4, 'OLD', '旧日历', 100, 0, 1);
INSERT INTO "incoming" VALUES
    ('RULE', '直尺', 400, 6),
    ('ERASE', '橡皮', 150, 12),
    ('BOOK', '练习本', 500, 3);
INSERT INTO "sale_lines" VALUES (1, 1, 2), (2, 2, 1);
