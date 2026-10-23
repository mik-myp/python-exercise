-- AI 原创中文练习，第 8 题：每年最低成本的全部并列者
-- 分别在 2023、2024 年寻找单位进球成本最低的所有运动员。候选必须有同年 performance 和 salaries、amount 非 NULL、goals > 0；按实数 amount/goals 的未舍入值决定最低及是否并列。每行代表一个年份与一个 player_id 的组合，同一人两年都最低可以有两行，同名不同 ID 不合并。列依次为 year、players.id AS player_id、name AS player_name、成本 AS cost_per_goal（万元/球，四舍五入 2 位小数，无需补尾随零）。排除无记录、NULL amount 及 0 goals；assists 不影响。先按 year，再按 player_id 升序，保留所有并列，不限人数。

