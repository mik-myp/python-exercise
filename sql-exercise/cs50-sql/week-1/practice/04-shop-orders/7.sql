-- AI 原创中文练习，第 7 题：当月没有已付款订单的顾客
-- 找出没有任何 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 订单的顾客。从未下单、仅其他月份下单、当月只有 pending 或 cancelled 都符合；有符合条件的空订单仍算有订单。每行一名顾客，列依次为 customers.id AS customer_id、name AS customer_name。商品 category 是否 NULL、是否有付款不改变判断。按 customer_id 升序，无数量上限。

