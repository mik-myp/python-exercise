-- AI 原创中文练习，第 5 题：全部场地的当月活动数
-- 对所有场地统计 event_date 从 2026-05-01 至 2026-05-31（包含两端）且 events.status = 'held' 的不同活动数。每行代表一个 venue_id；没有活动或没有符合条件活动的场地都保留且计 0；capacity 为 NULL 不排除。列依次为 venues.id AS venue_id、name AS venue_name、活动数 AS event_count。报名人数不改变活动数。先按 event_count 降序，再按 venue_id 升序，无数量上限。

