-- AI 原创中文练习，第 3 题：按顾客汇总订单与金额
-- 只统计 order_date 从 2026-07-01 至 2026-07-31（包含两端）且 orders.status = 'paid' 的订单。每行代表一名至少有一张此类订单的顾客；顾客按 ID 区分，同名不合并。列依次为 customers.id AS customer_id、name AS customer_name、订单数 AS order_count、这些订单商品总金额 AS total_amount（元）。空订单仍算一张，商品金额为 0；payments 不决定商品金额，NULL category 不影响。先按 total_amount 降序，再按 customer_id 升序，无数量上限。

