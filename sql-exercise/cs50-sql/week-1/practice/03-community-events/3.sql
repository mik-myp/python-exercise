-- AI 原创中文练习，第 3 题：到场数达到门槛
-- 在 event_date 从 2026-05-01 至 2026-05-31（包含两端）且 events.status = 'held' 的活动中，找出到场人数至少为 3 的活动；到场指 registrations.status = 'attended'，不是总报名数。每行代表一场活动，列依次为 events.id AS event_id、title、到场人数 AS attendee_count。NULL rating 的到场记录照计。先按 attendee_count 降序，再按 event_id 升序，无数量上限。

