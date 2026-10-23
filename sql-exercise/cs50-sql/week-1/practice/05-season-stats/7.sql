-- AI 原创中文练习，第 7 题：同一个人的进球增长
-- 找出同时有 2023、2024 两年 performance 且 2024 goals 严格大于 2023 goals 的运动员。每行代表一个 player_id，必须比较同一个人的两条记录，不按同名合并；不要求 salaries。列依次为 players.id AS player_id、name AS player_name、2023 goals AS goals_2023、2024 goals AS goals_2024、两年进球差（2024 减 2023）AS goal_increase。缺一年排除，0 goals 可参与，NULL assists 不影响。先按 goal_increase 降序，再按 player_id 升序，无数量上限。

