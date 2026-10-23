-- AI 原创中文练习，第 6 题：两年各自前二的共同身份
-- 分别建立 2023 年与 2024 年的单位进球成本前 2 名名单，再找出两份名单中共同的运动员。每年仅纳入同年表现及薪酬都有记录、amount 非 NULL、goals > 0 的人；成本为实数 amount/goals。每份名单先按未舍入成本升序，再按 player_id 升序，严格取 2 人，成本并列时也按 ID 截到 2 人。最终每行一名运动员，集合比较 player_id，不能比较姓名或把不同年份成本也当作身份。列依次为 players.id AS player_id、name AS player_name；按 player_id 升序。assists 不影响，最终不显示成本，无额外数量上限。

