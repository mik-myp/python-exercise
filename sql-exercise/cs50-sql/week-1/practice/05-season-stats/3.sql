-- AI 原创中文练习，第 3 题：2023 单位进球成本
-- 对 2023 年同时有表现与已知薪酬、且 goals > 0 的运动员，计算该年 amount 除以 goals 的实数成本，单位万元/球；不能做整数截断。每行一名运动员，列依次为 players.id AS player_id、name AS player_name、单位成本 AS cost_per_goal（四舍五入 2 位小数）。无薪酬、NULL amount、0 goals 排除，assists 是否 NULL 不影响。先按未舍入成本升序，再按 player_id 升序，无数量上限；展示值保留 2 位小数的数值精度，无需补尾随零。

