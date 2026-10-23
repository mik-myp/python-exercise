-- AI 拟题；作答留空。
-- 物理删除事件
-- 
-- 在 `3.sql` 创建 `audit_delete`，AFTER DELETE ON `tickets`。每删除一行写审计：编号与 `old_status` 来自 OLD，action 为 `removed`，`new_status` 为 NULL。不能用外键级联清除审计。此时仍未改变工单，审计仍为 0 行。

-- 在下方编写 SQL：

