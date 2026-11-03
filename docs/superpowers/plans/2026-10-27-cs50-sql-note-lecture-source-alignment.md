# CS50 SQL Week 0–6 笔记与课堂源码路线修整计划

## 目标

将 `week-0` 到 `week-6` 的主笔记从单纯的中文复习讲义，修整为“官方讲解路径 + 本地课堂源码 + 可复习语义”的桥梁：

- 保留复习讲义定位，不把官方笔记 1:1 翻译进 `note.md`。
- 每周显式给出课堂演示路线和对应 `lecture-source/` 文件。
- 每个核心知识点尽量落到“课堂阶段 → 源码 → 关键 SQL → 结果/结构变化 → 复习结论”。
- 标清源码的数据库、执行前提、状态依赖、预期错误和不可连续执行的脚本。
- 不复制完整源码；笔记保留最小关键片段并链接源码。
- 官方笔记与 SQLite / MySQL / PostgreSQL 官方文档冲突时，以数据库文档口径为准，并显式标注课程差异。
- 每完成一周，先深度检查该周官方主题覆盖、源码映射、状态提示、链接、SQL 语义和 Markdown，再进入下一周。

## 非目标

- 不把 `note.md` 改成官方笔记的逐句翻译。
- 不重建或大规模重写 `lecture-source/`。
- 不修改 Psets、Practice 或学习者作答。
- 不把每周笔记扩展成教材式百科；背景故事和低价值终端细节不回填。
- 不把源码文件全文复制到笔记中。

## 文件职责

- `规范.md`：固化本轮笔记结构、源码联动、纠偏和逐周深度检查规则。
- `sql-exercise/cs50-sql/week-N/lecture-source/README.md`：继续负责源码如何运行；本轮只在发现笔记必须依赖的执行事实缺失时小幅补充。
- `sql-exercise/cs50-sql/week-N/notes/note.md`：主笔记；增加课堂路线和源码锚点，重组必要章节，保留可运行关键示例。
- `学习背景.md`：所有周完成并通过检查后，仅记录“Week 0–6 笔记已按课堂源码路线修整并检查通过”，不把资料完成写成学习者掌握。

## 任务

### Task 1 — 修订规范，防止后续上下文压缩导致跑偏

修改 `规范.md`：

1. 在“文件位置与学习流程”或“内容组织”附近加入“课堂源码路线联动”规则。
2. 明确每周笔记开头要有“课堂演示路线”或等价索引。
3. 明确章节内部采用“讲解阶段 → 源码 → 最小 SQL → 结果/结构变化 → 结论”的组织方式。
4. 明确 `lecture-source/README.md` 与 `note.md` 的职责边界。
5. 明确有状态源码、预期错误、不同数据库环境、官方课程口径与数据库文档冲突的处理方式。
6. 明确逐周“深度检查通过后才进入下一周”的检查清单。

验收：

- `规范.md` 中的规则可独立指导后续会话，不依赖当前对话。
- 能看出本地笔记不是 1:1 官方翻译，而是课程路线和源码桥梁。
- 不改变 Psets / Practice 规则。

### Task 2 — Week 0

修改 `week-0/notes/note.md`：

- 增加课堂演示路线表，映射 SELECT、LIMIT、WHERE、NULL、LIKE、compound、range、dates、ORDER BY、aggregate。
- 说明单表库和课堂源码基本可按主题独立观察。
- 核心章节补齐源码锚点。
- 将源码演示、官方问答中的有用结论与本地复习讲义衔接。
- 保留现有正确边界：NULL、LIKE、范围端点、ORDER BY、LIMIT、聚合、DISTINCT。
- 删除或压缩与本周源码路线无关的泛化内容，避免笔记继续膨胀。

深度检查：

1. 对照官方 Week 0 主题清单，确认无核心主题遗漏。
2. 检查每个课堂源码文件是否有对应主题或明确说明未逐个展开。
3. 检查所有相对链接、SQL 分号、SQL 关键字大小写。
4. 用 Week 0 数据验证新增事实、行数和结果。
5. 确认没有把官方笔记 1:1 复制，也没有把源码全文搬入笔记。
6. 通过后才进入 Week 1。

### Task 3 — Week 1

修改 `week-1/notes/note.md`：

- 增加课堂路线：`nested.sql`、`joins.sql`、`sets.sql`、`groups.sql`。
- 明确 `longlist.db` 与 `sea_lions.db` 的切换和各自用途。
- 对 joins 的 6/8/5/6/8/9 行结果保留小型演示解释。
- 将 ER 图、键、子查询、IN、JOIN、集合、分组与源码阶段连接。
- 保持 SQLite 3.39+、NOT IN NULL、外连接计数等纠偏。

深度检查：

1. 对照官方 Week 1 主题清单。
2. 核对两个数据库的源码入口和切换提示。
3. 验证 joins 行数、集合交集、分组统计等关键结果。
4. 检查链接和 SQL 写法。
5. 通过后才进入 Week 2。

### Task 4 — Week 2

修改 `week-2/notes/note.md`：

- 增加 `schema0.sql`～`schema7.sql` 与 `alter0.sql`～`alter3.sql` 的课堂结构演进路线。
- 用“每个版本在空库观察”的规则贯穿。
- 保留从 riders/stations/visits 到 cards/stations/swipes 的设计演变。
- 明确每个阶段新增了什么规则，而不是只罗列语法。
- 保留 SQLite affinity、主键 NULL 边界、DEFAULT、CHECK 等文档纠偏。

深度检查：

1. 对照官方 Week 2 主题清单。
2. 确认 schema 演进阶段与源码文件一一可追溯。
3. 检查“不要连续执行同名建表/删表脚本”的提示。
4. 用临时 SQLite 库验证关键 affinity 行为。
5. 通过后才进入 Week 3。

### Task 5 — Week 3

修改 `week-3/notes/note.md`：

- 增加写入演示路线，映射 insert、CSV import、delete、foreign key actions、update、votes、triggers、soft delete。
- 每个状态段明确是否需要全新库、是否启用外键、是否包含预期错误。
- 说明源码文件之间不要盲目连续执行。
- 保留批量 INSERT 原子性、CSV 空字符串、AUTOINCREMENT、外键动作、触发器和软删除边界。

深度检查：

1. 对照官方 Week 3 主题清单。
2. 检查每个源码组的执行前提。
3. 验证 CSV 空字段、约束失败、触发器结果、软删除状态。
4. 检查链接和 SQL 写法。
5. 通过后才进入 Week 4。

### Task 6 — Week 4

修改 `week-4/notes/note.md`：

- 增加视图路线：simplifying、aggregating、temporary view/CTE、partitioning、securing、soft delete。
- 明确普通视图、临时视图、CTE 的生命周期。
- 标清重复创建视图、`DROP VIEW`、视图与底表的关系。
- 保留统计单位、SQLite 无权限系统、`INSTEAD OF` 触发器、恢复与新增差异。

深度检查：

1. 对照官方 Week 4 主题清单。
2. 检查每个源码文件是否映射。
3. 在临时副本上验证视图结果和软删除触发器行为。
4. 确认没有把“隐藏列”误写成权限控制。
5. 通过后才进入 Week 5。

### Task 7 — Week 5

修改 `week-5/notes/note.md`：

- 增加索引与并发实验路线。
- 明确 `where.sql`、`nested.sql`、`partial.sql`、`vacuum.sql`、`transactions.sql`、`race_conditions.sql` 的观察重点。
- 增加无索引/有索引执行计划对照。
- 强调临时副本、不可直接修改课堂库、两个连接和预期锁错误。
- 保留复合索引、covering index、partial index、VACUUM、事务失败状态、rollback journal 与 WAL 差异。

深度检查：

1. 对照官方 Week 5 主题清单。
2. 在临时库验证执行计划。
3. 验证事务失败后需要 ROLLBACK 的状态说明。
4. 检查并发实验是否明确要求两个连接。
5. 通过后才进入 Week 6。

### Task 8 — Week 6

修改 `week-6/notes/note.md`：

- 增加 MySQL 与 PostgreSQL 课堂路线，覆盖 navigate、types/alter、stored procedures、PostgreSQL、scaling、access controls、injection/prepared。
- 明确 shell 命令、客户端命令、SQL 三类不能混用。
- 补回对官方类型主题的取舍说明：CHAR/TEXT/BLOB/SET、日期时间类型、浮点/精确小数只保留决策所需部分。
- 保留 PostgreSQL 无原生 unsigned、VARCHAR 变长存储、prepared statement 参数绑定等纠偏。
- 标清每个 SQL 块所属数据库。

深度检查：

1. 对照官方 Week 6 主题清单。
2. 检查 MySQL / PostgreSQL / SQLite 环境标签。
3. 核对类型、权限、注入、prepared statement 的数据库文档口径。
4. 检查源码路径和客户端命令说明。
5. 通过后才做全项目收尾。

### Task 9 — 全项目最终检查与背景更新

执行：

1. 统一检查 7 周笔记的结构、源码路线表、链接、SQL 环境、分号、标题和术语。
2. 检查所有 `note.md` 中本地链接均存在。
3. 抽查或重跑关键 SQL 验证。
4. 确认没有修改学习者作答。
5. 更新 `学习背景.md` 当前进度，只记录本轮资料状态，不写“学习者已掌握”。

验收：

- Week 0–6 均有课堂源码路线和明确主题映射。
- 每周笔记仍适合复习，不是官方笔记翻译或源码堆砌。
- 每周在修改后均完成上述深度检查。
- 工作区只包含预期文档修改和原本已有的用户改动。
