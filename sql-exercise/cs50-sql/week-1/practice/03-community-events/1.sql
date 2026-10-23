-- AI 原创中文练习，第 1 题：当月已举办活动的明细
-- 列出 event_date 从 2026-05-01 至 2026-05-31（包含两端）且 events.status = 'held' 的活动。每行代表一场活动，即使没有报名也保留；不同 ID 的同名活动分开。列依次为 events.id AS event_id、title、venues.name AS venue_name、event_date。capacity 为 NULL 不排除活动。先按 event_date 升序，再按 event_id 升序，无数量上限。

