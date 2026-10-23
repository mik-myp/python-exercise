-- AI 原创固定输入；建表与写入是脚手架，不是需要作答的内容。
-- 警告：重新执行会重置本题组的 readings 表和数据；不会修改 1.sql～8.sql。
-- 请在本题组目录使用独立 practice.db，不要对其他作业或共享数据库运行。
-- 本组只有一张无外键的表；无需跨表删除排序，不访问其他表。
BEGIN;
DROP TABLE IF EXISTS "readings";
CREATE TABLE "readings" (
    "id" INTEGER PRIMARY KEY NOT NULL,
    "station" TEXT NOT NULL,
    "observed_on" TEXT NOT NULL,
    "temp_c" REAL,
    "rain_mm" REAL,
    "wind_kmh" REAL,
    "condition" TEXT
);
INSERT INTO "readings" ("id", "station", "observed_on", "temp_c", "rain_mm", "wind_kmh", "condition") VALUES
    (1, 'Harbor', '2026-10-01', 20, 0, 10, 'clear'),
    (2, 'Harbor', '2026-10-02', 22, 2, 12, 'rain'),
    (3, 'Hill', '2026-10-01', 18, NULL, 8, 'cloudy'),
    (4, 'Hill', '2026-10-02', NULL, 0, NULL, 'clear'),
    (5, 'Valley', '2026-10-01', 20, 5, 10, 'rain'),
    (6, 'Valley', '2026-10-02', 24, 0, 0, 'clear'),
    (7, 'Harbor', '2026-10-03', 22, NULL, 15, 'cloudy'),
    (8, 'Hill', '2026-10-03', 16, 3, 20, 'rain'),
    (9, 'Valley', '2026-10-03', NULL, NULL, 5, NULL),
    (10, 'Ridge', '2026-10-01', 18, 1, 8, 'rain'),
    (11, 'Ridge', '2026-10-02', 20, 0, NULL, 'clear'),
    (12, 'Ridge', '2026-10-03', 24, 4, 12, 'rain'),
    (13, 'Harbor', '2026-10-04', 20, 0, 10, 'clear'),
    (14, 'Hill', '2026-10-04', 18, 2, 8, 'rain'),
    (15, 'Valley', '2026-10-04', 22, 0, 0, 'clear'),
    (16, 'Ridge', '2026-10-04', NULL, NULL, NULL, NULL);
COMMIT;
