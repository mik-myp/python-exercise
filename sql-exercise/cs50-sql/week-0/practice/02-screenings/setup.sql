-- AI 原创固定输入；建表与写入是脚手架，不是需要作答的内容。
-- 警告：重新执行会重置本题组的 screenings 表和数据；不会修改 1.sql～8.sql。
-- 请在本题组目录使用独立 practice.db，不要对其他作业或共享数据库运行。
-- 本组只有一张无外键的表；无需跨表删除排序，不访问其他表。
BEGIN;
DROP TABLE IF EXISTS "screenings";
CREATE TABLE "screenings" (
    "id" INTEGER PRIMARY KEY NOT NULL,
    "title" TEXT NOT NULL,
    "starts_on" TEXT,
    "release_year" INTEGER,
    "language" TEXT NOT NULL,
    "venue" TEXT NOT NULL,
    "price" REAL,
    "seats_left" INTEGER
);
INSERT INTO "screenings" ("id", "title", "starts_on", "release_year", "language", "venue", "price", "seats_left") VALUES
    (1, 'River Echo', '2023-12-31', 2019, 'English', 'Hall A', 30, 0),
    (2, 'City Loop', '2024-01-01', 2021, 'English', 'Hall A', 30, 12),
    (3, 'Quiet Lake', '2024-02-29', 2020, 'French', 'Hall B', NULL, 5),
    (4, 'Bright Road', '2024-06-15', 2023, 'English', 'Hall A', 45, NULL),
    (5, 'Winter Song', '2024-12-31', 2019, 'Korean', 'Hall B', 40, 8),
    (6, 'Open Sky', '2025-01-01', 2021, 'English', 'Hall C', 35, 10),
    (7, 'City Loop', '2025-06-01', 2021, 'English', 'Hall B', 30, 0),
    (8, 'Amber Day', '2025-12-31', 2023, 'French', 'Hall A', 45, 6),
    (9, 'North Wind', '2026-01-01', 2019, 'English', 'Hall C', 25, 20),
    (10, 'Paper Boat', '2024-03-01', 2022, 'English', 'Hall B', 30, 3),
    (11, 'Red Leaf', '2024-10-10', 2023, 'Korean', 'Hall C', NULL, NULL),
    (12, 'Late Train', '2023-01-01', 2020, 'French', 'Hall A', 20, 1),
    (13, 'Blue Door', '2024-01-02', 2019, 'English', 'Hall C', 30, 9),
    (14, 'Empty Stage', NULL, 2023, 'English', 'Hall A', 0, 0),
    (15, 'Silent Frame', '2024-12-30', NULL, 'French', 'Hall B', 25, 4),
    (16, 'Long Walk', '2024-07-01', 2021, 'English', 'Hall A', 40, 8),
    (17, 'Bright Road', '2024-06-15', 2023, 'English', 'Hall B', 45, 7),
    (18, 'Narrow Bridge', '2025-12-31', 2020, 'English', 'Hall B', 20, 2);
COMMIT;
