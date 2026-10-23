-- AI 原创练习的固定表与数据脚手架，不是待作答的设计题。
-- 警告：重置此题组同名表及数据；请只在本题组独立 practice.db 中运行。
-- 不会修改任何 .sql 作答文件。
PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS "authorship";
DROP TABLE IF EXISTS "books";
DROP TABLE IF EXISTS "authors";

CREATE TABLE "authors" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL, "country" TEXT
);
INSERT INTO "authors" VALUES
    (1, 'Maya Lin', 'US'),
    (2, 'Omar Reed', 'UK'),
    (3, 'Maya Lin', 'CA'),
    (4, 'Noor Hale', NULL),
    (5, 'Ivo Chen', 'SG'),
    (6, 'Ava Stone', 'US');

CREATE TABLE "books" (
    "id" INTEGER PRIMARY KEY, "title" TEXT NOT NULL, "published_year" INTEGER
);
INSERT INTO "books" VALUES
    (1, 'River Map', 2020),
    (2, 'Night Signal', 2021),
    (3, 'Silent Coast', NULL),
    (4, 'River Map', 2022),
    (5, 'Paper Birds', 2021),
    (6, 'Open Sky', 2019),
    (7, 'Stone Path', 2023),
    (8, 'Small Islands', 2021),
    (9, 'Shared Light', 2024);

CREATE TABLE "authorship" (
    "book_id" INTEGER NOT NULL REFERENCES "books"("id"),
    "author_id" INTEGER NOT NULL REFERENCES "authors"("id"),
    PRIMARY KEY ("book_id", "author_id")
);
INSERT INTO "authorship" VALUES
    (1, 1),
    (1, 2),
    (1, 6),
    (2, 2),
    (3, 3),
    (4, 3),
    (4, 4),
    (5, 1),
    (7, 4),
    (8, 2),
    (8, 3),
    (9, 6);

COMMIT;
