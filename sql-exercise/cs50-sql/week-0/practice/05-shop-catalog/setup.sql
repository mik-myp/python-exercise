-- AI 原创固定输入；建表与写入是脚手架，不是需要作答的内容。
-- 警告：重新执行会重置本题组的 products 表和数据；不会修改 1.sql～8.sql。
-- 请在本题组目录使用独立 practice.db，不要对其他作业或共享数据库运行。
-- 本组只有一张无外键的表；无需跨表删除排序，不访问其他表。
BEGIN;
DROP TABLE IF EXISTS "products";
CREATE TABLE "products" (
    "id" INTEGER PRIMARY KEY NOT NULL,
    "name" TEXT NOT NULL,
    "category" TEXT NOT NULL,
    "brand" TEXT,
    "price" REAL,
    "stock" INTEGER,
    "rating" REAL,
    "listed_on" TEXT NOT NULL
);
INSERT INTO "products" ("id", "name", "category", "brand", "price", "stock", "rating", "listed_on") VALUES
    (1, 'Desk Lamp', 'home', 'Orbit', 25, 8, 4.5, '2026-01-01'),
    (2, 'Travel Mug', 'outdoor', 'Field', 18, 0, 4.2, '2026-01-02'),
    (3, 'Desk Lamp', 'home', 'Nova', 25, 3, 4.5, '2026-01-03'),
    (4, 'Cable Kit', 'tech', 'Orbit', 12, 20, 4.8, '2026-01-04'),
    (5, 'Notebook', 'office', 'PaperFox', 6, 50, NULL, '2026-01-05'),
    (6, 'Trail Bottle', 'outdoor', 'Field', 18, 10, 4.5, '2026-01-06'),
    (7, 'Keyboard', 'tech', 'Nova', 45, 5, 4.8, '2026-01-07'),
    (8, 'Mouse', 'tech', NULL, 25, 0, 4.2, '2026-01-08'),
    (9, 'Pen Set', 'office', 'PaperFox', 6, 20, 4.5, '2026-01-09'),
    (10, 'Storage Box', 'home', 'Orbit', 15, NULL, 4.0, '2026-01-10'),
    (11, 'Pocket Radio', 'tech', 'Field', 45, 2, NULL, '2026-01-11'),
    (12, 'Picnic Mat', 'outdoor', NULL, 25, 4, 4.8, '2026-01-12'),
    (13, 'Desk Mat', 'office', 'Nova', 15, 6, 4.5, '2026-01-13'),
    (14, 'Reading Light', 'home', 'Orbit', NULL, 7, 4.0, '2026-01-14'),
    (15, 'Gift Card', 'gift', NULL, 20, 100, NULL, '2026-01-15'),
    (16, 'Phone Stand', 'tech', 'Nova', 12, 20, 4.8, '2026-01-16'),
    (17, 'Travel Mug', 'outdoor', 'Field', 18, 6, 4.2, '2026-01-17'),
    (18, 'Blank Label', 'office', 'PaperFox', 0, 12, NULL, '2026-01-18');
COMMIT;
