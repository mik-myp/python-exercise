# 维修工单与审计

**AI 拟题，8 题连续执行。** 一行工单代表一次报修，一行审计代表一次操作事件。审计中的工单编号是历史快照，特意不设外键，以便物理删除工单后保留事件。

## 字段与固定输入

| 表 | 字段 | 含义 |
|---|---|---|
| `tickets` | `id` | 工单主键 |
| `tickets` | `title` | 必填报修内容 |
| `tickets` | `status` | `open` 或 `closed` |
| `tickets` | `deleted` | 0 正常、1 软删除；非空，默认 0 |
| `audit` | `id` | 审计流水主键 |
| `audit` | `ticket_id` | 事件发生时的工单编号，无外键 |
| `audit` | `action` | `created`、`status`、`removed` |
| `audit` | `old_status` | 事件前状态，按题意可为 NULL |
| `audit` | `new_status` | 事件后状态，按题意可为 NULL |

起点有 3 张工单、0 条审计、0 个触发器。初始数据在建立触发器之前写入，因此不要补记它们的创建事件。

## 使用

```sh
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
sqlite3 -bail -cmd 'PRAGMA foreign_keys = ON;' practice.db < 1.sql
sqlite3 -bail -cmd 'PRAGMA foreign_keys = ON;' practice.db < 2.sql
```

按 1～8 连续执行，前 3 题只创建触发器。自检只在初始化后运行，应输出 `ok`，不承担答案检查。重试时重置全套再重放之前题号，不能反复对同一状态新增触发器。

## 第 1 题：新增事件

在 `1.sql` 创建名为 `audit_insert` 的 AFTER INSERT 触发器，附着于 `tickets`。每新增一行，就自动写一行审计：`ticket_id` 为新编号，`action` 为 `created`，`old_status` 为 NULL，`new_status` 为新状态；审计 id 自动生成。此题不新增工单，不手动写审计数据。

## 第 2 题：状态更新事件

在 `2.sql` 创建 `audit_status`，AFTER UPDATE OF `status` ON `tickets`。每行被该类 UPDATE 匹配都写审计：编号来自被更新行，action 为 `status`，其余两列记录 OLD 与 NEW 的状态。**即使新旧值相同，也要求记一条**；不加“值变化才记录”的附加条件。

## 第 3 题：物理删除事件

在 `3.sql` 创建 `audit_delete`，AFTER DELETE ON `tickets`。每删除一行写审计：编号与 `old_status` 来自 OLD，action 为 `removed`，`new_status` 为 NULL。不能用外键级联清除审计。此时仍未改变工单，审计仍为 0 行。

## 第 4 题：批量新增与关闭

在 `4.sql` 用一条 INSERT 依次新增 `修理窗户`、`清理排水口`，状态均为 `open`，编号自动生成、删除标记用默认值。然后将工单 1 改为 `closed`。

不手动写 `audit`。最后查询 `ticket_id, action, old_status, new_status`，按审计 `id` 升序，3 行 4 列；工单共 5 行。

## 第 5 题：软删除不等于 DELETE

在 `5.sql` 将编号 2 的工单标记 `deleted = 1`，不改状态。随后查询审计总数，别名 `event_count`（1 行 1 列），并查询该工单 `id, deleted`（1 行 2 列）。软删除使用 UPDATE deleted，因此本题不应新增审计。

## 第 6 题：只展示可见已关闭工单

在 `6.sql` 仅查询 `deleted = 0` 且 `status = 'closed'` 的工单，输出 `id, title`，按 `id` 升序，1 行 2 列。此题只查，不改变物理数据、标记或审计。

## 第 7 题：恢复与同值更新

在 `7.sql` 先将编号 2 的删除标记恢复为 0，再对其执行一次显式的 `status = status` 更新。前者不记审计，后者按第 2 题规则写一条新审计。

随后输出该工单的全部审计 `ticket_id, action, old_status, new_status`，按审计 `id` 升序，1 行 4 列。注释解释：UPDATE OF 监测指定列被写入，是否发生值变化是另一个条件。

## 第 8 题：物理删除并保留历史

在 `8.sql` 物理删除编号 3 的工单，仅删这一张，不删除审计；由触发器记事件。随后输出全部审计 `ticket_id, action, old_status, new_status`，按 `id` 升序，5 行 4 列；再查询工单总数 `ticket_count`（1 行 1 列），物理工单应为 4 张。

## 验收

需从全新输入运行 8 题，核对每一步事件内容、次数、顺序及软／硬删除区别，并在临时库额外验证一条语句影响多行时逐行记日志。输入自检不会创建或代替目标触发器；参考实现只在临时位置验证，不入库。
