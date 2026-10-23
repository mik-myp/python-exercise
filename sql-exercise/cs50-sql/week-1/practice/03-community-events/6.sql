-- AI 原创中文练习，第 6 题：有到场但没有缺席记录
-- 只在 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 的活动内比较：找出至少一条 registrations.status = 'attended'，且没有任何 status = 'no_show' 记录的参与者。status = 'cancelled' 不算缺席；区间外及已取消活动中的记录均不参与比较。每行代表一个 participant_id，列依次为 participants.id AS participant_id、name AS participant_name；rating 为 NULL 不影响判断。按 participant_id 升序，无数量上限。

