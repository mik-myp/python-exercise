-- AI 原创中文练习，第 4 题：商品与付款分别核对
-- 对 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的每张订单，同时列出全部商品金额与全部实付金额。每行一张订单，列依次为 orders.id AS order_id、商品合计 AS order_total、实付合计 AS paid_total（金额均为元）。无明细合计为 0，无付款合计为 0；两边各按原始记录贡献一次，多笔付款不能重复累计商品金额，多条商品也不能重复累计付款。NULL category 无影响。按 order_id 升序，无数量上限。

