-- AI 原创中文练习，第 5 题：找出仍欠款的订单
-- 在 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的订单中，找出商品合计严格大于实付合计的订单；业务 status 不能替代金额比较。每行代表一张欠款订单，列依次为 orders.id AS order_id、商品合计减实付合计 AS amount_due（元）。无明细或无付款时该侧金额按 0；足额或多付均不出现，NULL category 无影响。先按 amount_due 降序，再按 order_id 升序，无数量上限。

