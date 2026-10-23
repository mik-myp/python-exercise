-- AI 原创中文练习，第 4 题：重复参与者
-- 找出到场过至少 2 场不同活动的参与者；只计 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 且 registrations.status = 'attended' 的记录。每行代表一个 participant_id，同名不能合并。列依次为 participants.id AS participant_id、name AS participant_name、到场活动数 AS attended_event_count。rating 是否 NULL 不影响计数。按 participant_id 升序，无数量上限。

