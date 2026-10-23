-- AI 原创中文练习，第 7 题：有到场者未评分的活动
-- 找出至少一位到场者 rating 为 NULL 的活动；仍限定 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held'、registrations.status = 'attended'。每行代表一场活动，多位未评分仍只出现一次；零到场不能当成有一位未评分到场者。列依次为 events.id AS event_id、title。按 event_id 升序，无数量上限。

