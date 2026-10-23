-- AI 拟题；作答留空。
-- 状态更新事件
-- 
-- 在 `2.sql` 创建 `audit_status`，AFTER UPDATE OF `status` ON `tickets`。每行被该类 UPDATE 匹配都写审计：编号来自被更新行，action 为 `status`，其余两列记录 OLD 与 NEW 的状态。**即使新旧值相同，也要求记一条**；不加“值变化才记录”的附加条件。

-- 在下方编写 SQL：

