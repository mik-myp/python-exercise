-- AI 拟题的固定测试数据。先完成结构，再在新的空库中导入一次；不是作答答案。
INSERT INTO "members" ("id", "name", "email", "level", "credits") VALUES (1, 'Ada', 'ada@example.com', 'standard', 20);
INSERT INTO "members" ("id", "name", "email", "level", "credits") VALUES (2, 'Bo', NULL, 'plus', 0);
INSERT INTO "members" ("id", "name", "email", "credits") VALUES (3, 'Chen', 'chen@example.com', 10);
INSERT INTO "members" ("id", "name", "email") VALUES (4, 'Dora', NULL);
INSERT INTO "members" ("id", "name", "email", "level", "credits") VALUES (5, 'Eli', 'eli@example.com', 'plus', 5);
INSERT INTO "members" ("id", "name", "email") VALUES (6, 'Ada', 'ada2@example.com');
