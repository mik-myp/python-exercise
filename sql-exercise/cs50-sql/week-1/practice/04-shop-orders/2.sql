-- AI 原创中文练习，第 2 题：每张订单的商品合计
-- 统计 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的每张订单商品金额。每行代表一张订单，金额为所有明细的 quantity × unit_price 之和，与 payments 无关；没有商品明细也保留，金额为 0。列依次为 orders.id AS order_id、customer_id、商品金额 AS order_total（元）。NULL category 不影响金额。按 order_id 升序，无数量上限。

