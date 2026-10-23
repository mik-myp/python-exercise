-- AI 原创中文练习，第 2 题：零到场活动也进入汇总
-- 对 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 的每场活动，统计 registrations.status = 'attended' 的人数和这些到场者的平均评分。每行代表一场活动；零到场也保留。列依次为 events.id AS event_id、title、到场数 AS attendee_count、平均分 AS average_rating（四舍五入 2 位小数）。NULL rating 不计入平均分，但仍计到场；无已知评分时平均分为 NULL，零到场计数为 0。先按 attendee_count 降序，再按 event_id 升序，无数量上限。

