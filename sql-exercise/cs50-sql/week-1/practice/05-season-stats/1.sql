-- AI 原创中文练习，第 1 题：同人同年的配对明细
-- 仅考虑 year 为 2023 或 2024，列出同时有 performance 与 salaries 记录的运动员赛季。每行代表一个 player_id 与 year 的组合，必须同时按身份和年份配对；不能用姓名匹配。列依次为 players.id AS player_id、name AS player_name、performance.year AS year、goals、salaries.amount AS salary。amount 为 NULL 仍保留，因为记录存在；缺任何一侧记录的不出现，0 goals 保留，assists 是否 NULL 不影响。先按 player_id，再按 year 升序，无数量上限。

