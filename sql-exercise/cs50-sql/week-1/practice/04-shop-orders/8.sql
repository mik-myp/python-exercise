-- AI 原创中文练习，第 8 题：买过两种同名商品的顾客
-- 找出在 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的订单中，既买过 product_id = 1、又买过 product_id = 3 的顾客；可以来自不同订单。两种商品的 name 都是 'Tea'，仍是两个身份，不能用名称交集代替 ID。每行一名顾客，列依次为 customers.id AS customer_id、name AS customer_name；同名顾客分开，NULL category 不影响。按 customer_id 升序，无数量上限。

