-- 演示用视图隐藏敏感列；SQLite 视图本身不提供访问控制
-- 使用 rideshare.db；开头建表仅适用于尚无 rides 的空库

CREATE TABLE "rides" (
    "id" INTEGER,
    "origin" TEXT NOT NULL,
    "destination" INTEGER NOT NULL,
    "rider" TEXT NOT NULL,
    PRIMARY KEY("id")
);

INSERT INTO "rides" ("origin", "destination", "rider")
VALUES
('Good Egg Galaxy', 'Honeyhive Galaxy', 'Peach'),
('Castle Courtyard', 'Cascade Kingdom', 'Mario'),
('Metro Kingdom', 'Mushroom Kingdom', 'Luigi'),
('Seaside Kingdom', 'Deep Woods', 'Bowser');

-- 显示全部行程信息
SELECT * FROM "rides";

-- 仅显示部分列
SELECT "id", "origin", "destination" FROM "rides";

-- 用固定文本标明乘客匿名
SELECT "id", "origin", "destination", 'Anonymous' AS "rider" FROM "rides";

-- 创建视图
CREATE VIEW "analysis" AS
SELECT "id", "origin", "destination", 'Anonymous' AS "rider" FROM "rides";

-- 查询视图
SELECT "origin", "destination", "rider" FROM "analysis";
