-- 固定的合法数据，由人工智能拟定；请先完成建表，并只在新空库中导入一次。
-- 本文件是数据脚手架，不是本周的写入作业，也不包含建表语句。
INSERT INTO "authors" ("id", "name", "country", "contact_email") VALUES
(1, '林青', 'CN', 'lin.author@example.test'),
(3, '陈禾', 'CN', NULL),
(4, '叶知', 'SG', 'ye@example.test'),
(5, '周望', NULL, NULL),
(6, '许宁', 'CN', 'xu@example.test');
INSERT INTO "authors" ("id", "name") VALUES (2, '林青');
INSERT INTO "books" ("id", "title", "isbn", "publication_year") VALUES
(1, '山间来信', 'AI-BOOK-001', 2024),
(2, '潮汐笔记', 'AI-BOOK-002', 2025),
(3, '山间来信', 'AI-BOOK-003', NULL),
(4, '夜行地图', 'AI-BOOK-004', 2025),
(5, '河岸档案', 'AI-BOOK-005', 2023);
INSERT INTO "books" ("id", "title", "isbn") VALUES (6, '待编目录', 'AI-BOOK-006');
INSERT INTO "book_authors" ("book_id", "author_id", "credit_order") VALUES
(1, 1, 1), (1, 3, 2),
(2, 1, 1), (2, 4, 2),
(3, 2, 1),
(4, 3, 1), (4, 4, 2),
(5, 5, 1), (5, 1, 2), (5, 3, 3);
