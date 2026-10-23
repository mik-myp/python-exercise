-- AI 拟题；作答留空。
-- 批量新增与关闭
-- 
-- 在 `4.sql` 用一条 INSERT 依次新增 `修理窗户`、`清理排水口`，状态均为 `open`，编号自动生成、删除标记用默认值。然后将工单 1 改为 `closed`。
-- 
-- 不手动写 `audit`。最后查询 `ticket_id, action, old_status, new_status`，按审计 `id` 升序，3 行 4 列；工单共 5 行。

-- 在下方编写 SQL：

