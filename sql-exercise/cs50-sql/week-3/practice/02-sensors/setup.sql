-- AI 原创固定脚手架；导入与清洗由学习者完成。重置整个连续题组。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS "readings";
DROP TABLE IF EXISTS "raw_readings";
DROP TABLE IF EXISTS "stations";
CREATE TABLE "stations" (
    "id" INTEGER PRIMARY KEY,
    "code" TEXT NOT NULL UNIQUE,
    "name" TEXT NOT NULL
);
CREATE TABLE "raw_readings" (
    "station_code" TEXT,
    "sampled_at" TEXT,
    "concentration" TEXT,
    "state" TEXT
);
CREATE TABLE "readings" (
    "id" INTEGER PRIMARY KEY,
    "station_id" INTEGER NOT NULL REFERENCES "stations" ("id"),
    "sampled_at" TEXT NOT NULL,
    "concentration" REAL CHECK ("concentration" >= 0),
    UNIQUE ("station_id", "sampled_at")
);
INSERT INTO "stations" VALUES (1, 'NORTH', '北站'), (2, 'SOUTH', '南站'), (3, 'WEST', '西站');
