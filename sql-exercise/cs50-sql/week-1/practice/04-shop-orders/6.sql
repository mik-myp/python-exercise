-- AI 原创中文练习，第 6 题：商品销量达到门槛
-- 只计 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的商品明细，找出销售件数合计至少为 3 的商品。每行一个 product_id，同名商品分开统计；件数不是明细条数。列依次为 products.id AS product_id、name AS product_name、总件数 AS units_sold、商品金额合计 AS revenue（元，不用实付金额）。category 为 NULL 不排除；无销量商品不达门槛。先按 units_sold 降序，再按 product_id 升序，无数量上限。

