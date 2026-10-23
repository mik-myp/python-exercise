-- AI 拟题的固定测试数据。先完成结构，再在新的空库中导入一次；不是作答答案。
INSERT INTO "samples" VALUES (1, 'leading-zero', '025', 25, '25.0', 25, '025');
INSERT INTO "samples" VALUES (2, 'decimal', '3.5', 3.5, '3.5', '3.5', 3.5);
INSERT INTO "samples" VALUES (3, 'word', 'hello', 'hello', 'hello', 'hello', 'hello');
INSERT INTO "samples" VALUES (4, 'missing', NULL, NULL, NULL, NULL, NULL);
INSERT INTO "samples" VALUES (5, 'exponent', '3.0e+5', '3.0e+5', '3.0e+5', '3.0e+5', '3.0e+5');
INSERT INTO "samples" VALUES (6, 'binary', X'4142', X'4142', X'4142', X'4142', X'4142');
