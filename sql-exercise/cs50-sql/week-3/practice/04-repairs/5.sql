-- AI 拟题；作答留空。
-- 软删除不等于 DELETE
-- 
-- 在 `5.sql` 将编号 2 的工单标记 `deleted = 1`，不改状态。随后查询审计总数，别名 `event_count`（1 行 1 列），并查询该工单 `id, deleted`（1 行 2 列）。软删除使用 UPDATE deleted，因此本题不应新增审计。

-- 在下方编写 SQL：

