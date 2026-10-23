-- AI 原创中文练习，第 4 题：有表现但薪酬不明
-- 找出有 performance.year = 2024 的表现记录，但同年没有 salaries 记录、或同年 salaries.amount 为 NULL 的运动员。每行代表一名运动员，两种未知情况均应保留。列依次为 players.id AS player_id、name AS player_name、goals、同年 amount AS salary（未知时显示 NULL）。0 goals 不排除，assists 不影响；其他年的薪酬不能补用。按 player_id 升序，无数量上限。

