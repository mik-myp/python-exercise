-- AI 原创中文练习，第 8 题：到场最多的所有参与者
-- 在 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 的活动内，按 registrations.status = 'attended' 统计每人的不同到场活动数，找出到场数达到全体最大值的所有参与者，保留全部并列。每行代表一个 participant_id，不能按姓名合并。列依次为 participants.id AS participant_id、name AS participant_name、到场数 AS attended_event_count。NULL rating 照计到场；零到场者仅在最大值也为 0 时才可能入选。按 participant_id 升序，无数量上限。

