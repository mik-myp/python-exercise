-- AI 拟题；作答留空。
-- 新增事件
-- 
-- 在 `1.sql` 创建名为 `audit_insert` 的 AFTER INSERT 触发器，附着于 `tickets`。每新增一行，就自动写一行审计：`ticket_id` 为新编号，`action` 为 `created`，`old_status` 为 NULL，`new_status` 为新状态；审计 id 自动生成。此题不新增工单，不手动写审计数据。

-- 在下方编写 SQL：

