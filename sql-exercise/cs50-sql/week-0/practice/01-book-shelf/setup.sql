-- AI 原创固定输入；建表与写入是脚手架，不是需要作答的内容。
-- 警告：重新执行会重置本题组的 books 表和数据；不会修改 1.sql～8.sql。
-- 请在本题组目录使用独立 practice.db，不要对其他作业或共享数据库运行。
-- 本组只有一张无外键的表；无需跨表删除排序，不访问其他表。
BEGIN;
DROP TABLE IF EXISTS "books";
CREATE TABLE "books" (
    "id" INTEGER PRIMARY KEY NOT NULL,
    "title" TEXT NOT NULL,
    "author" TEXT,
    "genre" TEXT NOT NULL,
    "published_year" INTEGER NOT NULL,
    "pages" INTEGER NOT NULL,
    "rating" REAL,
    "shelf" TEXT
);
INSERT INTO "books" ("id", "title", "author", "genre", "published_year", "pages", "rating", "shelf") VALUES
    (1, 'River Notes', 'Mira Stone', 'fiction', 2018, 240, 4.5, 'A1'),
    (2, 'SQL Field Guide', 'Lee Park', 'technology', 2023, 320, 4.8, 'B1'),
    (3, 'Night Train', 'Mira Stone', 'fiction', 2020, 180, 4.2, NULL),
    (4, 'Garden Journal', 'Sam Reed', 'nature', 2019, 150, NULL, 'A2'),
    (5, 'River Notes', 'Alex Chen', 'essay', 2021, 210, 4.5, 'A1'),
    (6, 'The Small SQL Book', 'Lee Park', 'technology', 2024, 120, 4.2, 'B2'),
    (7, 'Stone Paths', NULL, 'poetry', 2017, 80, 3.9, NULL),
    (8, 'Quiet Rooms', 'Dana Wu', 'fiction', 2022, 300, NULL, 'A2'),
    (9, 'Morning Light', 'Sam Reed', 'poetry', 2020, 96, 4.8, 'C1'),
    (10, 'Deep Sea', 'Noor Ali', 'nature', 2016, 280, 4.2, 'C1'),
    (11, 'SQL Practice Log', NULL, 'technology', 2021, 200, NULL, 'B1'),
    (12, 'River Map', 'Alex Chen', 'nature', 2023, 220, 4.5, 'A1'),
    (13, 'Winter Letter', 'Dana Wu', 'essay', 2024, 140, 4.2, NULL),
    (14, 'Blue Window', 'Noor Ali', 'fiction', 2020, 240, 4.5, 'A2'),
    (15, 'City Sketches', 'Alex Chen', 'essay', 2019, 160, 3.9, 'C2'),
    (16, 'Paper Trails', 'Mira Stone', 'fiction', 2025, 260, NULL, 'A3');
COMMIT;
