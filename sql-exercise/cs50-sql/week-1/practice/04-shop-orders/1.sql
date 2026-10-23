-- AI 原创中文练习，第 1 题：商品行明细
-- 对 order_date 从 2026-07-01 至 2026-07-31（包含两端）且 orders.status = 'paid' 的订单，列出已有商品明细。每行代表一个 order_id 与 line_no 的组合，不按商品或订单合并，空订单不产生明细行。列依次为 order_id、line_no、product_id、products.name AS product_name、quantity、本行 quantity × unit_price AS line_total（元）。category 为 NULL 不排除商品。先按 order_id，再按 line_no 升序，无数量上限。

