-- 子表固定数据；先完成 schema.sql，再导入本文件。
INSERT INTO "enrollments" ("member_id", "group_id") VALUES
    (1, 1),
    (2, 1),
    (2, 2),
    (3, 2),
    (4, 3);
INSERT INTO "bookings" ("id", "member_id", "booked_on") VALUES
    (1, 2, '2026-10-10'),
    (2, 1, '2026-10-11');
INSERT INTO "messages" ("id", "sender_id", "body") VALUES
    (1, 2, '周末活动提醒'),
    (2, 1, '已收到'),
    (3, NULL, '历史匿名留言'),
    (4, 2, '补充报名说明');
