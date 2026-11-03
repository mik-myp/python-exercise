# CS50 SQL Practice 循序渐进调整实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 调整 Week 0～6 的全部 32 套 Practice，使题目限定在当周知识范围内，套内与套间持续递进，且套级 README 只含表描述和题目需求。

**Architecture:** 以周为独立实施单元，每套保留 8 个编号任务和现有作答文件。用临时结构检查器保证 README 与编号格式，用逐周难度清单审查认知递进，用临时参考实现和完整状态序列验证题目可执行；参考答案和临时库不进入项目。

**Tech Stack:** Markdown、SQLite、Python 3 标准库、现有 MySQL／PostgreSQL 临时验证环境。

**Spec:** `docs/superpowers/specs/2026-10-26-cs50-sql-practice-progression-design.md`

## Global Constraints

- 保留 7 周、32 套、每套 8 项任务及现有目录。
- 每套只使用当周和必要前周知识；Week 0 禁止 `GROUP BY`，其他周同样不得超前。
- 套级 README 只含标题、表／字段描述和 `## 题目`；周级 README 统一承担 AI 拟题声明、运行方式和导航。
- 不覆盖 `1.sql`～`8.sql`、`design.md`、`answers.md`、`schema.sql`、`migration.sql` 等作答载体中的学习者内容。
- 参考实现、验证脚本、临时数据库和结果明细放在项目外临时目录；项目内只保留题目、固定数据、探针和必要说明。
- 不在本计划中修改官方 Psets、课堂笔记或学习路线，不把资料准备记成学习者掌握。
- 工作区已有未提交修改；不重置、不清理、不自动提交用户现有工作。

## Review Focus

1. **周知识范围：** Week 0 的整体聚合不能被写成 `GROUP BY`；各周新增方法必须能在当周笔记范围中找到依据。
2. **套间接续：** 下一套第 1 题必须复用上一套后半段的核心方法，最后一套不能比前一套最后一题简单。
3. **有状态序列：** 写入、事务和迁移题从干净 setup 按 1～8 连续执行，提交、回滚和重置后的前置状态必须一致。
4. **边界可验证：** NULL、0、空集、并列、重复同名、多对多扇出和失败路径必须由固定数据或探针覆盖。
5. **作答保护：** 调整前后的作答载体内容必须保持一致；若只改题号注释，差异不得包含学习者 SQL 或文字。

---

## Task 1：建立红色基线和临时验证工具

**Files:**
- 项目外：`$TMPDIR/cs50-sql-practice-progression/check_readmes.py`
- 项目外：`$TMPDIR/cs50-sql-practice-progression/progression-checklist.md`
- 项目外：`$TMPDIR/cs50-sql-practice-progression/answer-hashes-before.txt`

- [ ] **Step 1：编写结构检查器，先对当前项目运行**

检查器断言：32 套均存在；每套恰好有编号 1～8；套级 README 除标题、表描述和题目外没有“本地验证”等额外板块；周级 README 有 AI 拟题声明；Week 0 题目不得要求 `GROUP BY`。

Run: `python3 "$TMPDIR/cs50-sql-practice-progression/check_readmes.py"`.
Expected: FAIL，至少报告 Week 0 五套“本地验证”板块；错误应来自当前旧格式，不是脚本异常。

- [ ] **Step 2：记录难度红色基线**

把上一轮审查确认的具体回落点写入清单，包括 Week 0 气象站→小店、Week 1 商店订单→赛季、Week 2 校园第 4→5 题、Week 3 维修第 4→5 题、Week 4 学习第 3→4 题、Week 5 抢票第 5→6 题、Week 6 美术馆第 3→4 题，以及各套开头不回退的检查项。

Expected: 当前版本在清单中标记为未满足，不能用“文件存在”代替难度判断。

- [ ] **Step 3：保存作答载体哈希**

记录全部编号 SQL、`design.md`、`answers.md`、`schema.sql`、`migration.sql` 的路径、哈希和非空状态，供每周及最终比较。

Expected: 清单生成成功；当前编号 SQL 无学习者 SQL 正文，不据此假定其他载体也为空。

## Task 2：调整 Week 0 与 Week 1 查询题

**Files:**
- `sql-exercise/cs50-sql/week-0/practice/README.md`
- `sql-exercise/cs50-sql/week-0/practice/*/README.md`
- `sql-exercise/cs50-sql/week-1/practice/README.md`
- `sql-exercise/cs50-sql/week-1/practice/*/README.md`
- 仅在新需求缺少边界数据时修改对应 `setup.sql`
- 项目外：对应周临时参考实现与结果文件

- [ ] **Step 1：先运行红色检查**

Run: `python3 "$TMPDIR/cs50-sql-practice-progression/check_readmes.py"`.
Expected: 两周仍命中旧 README 格式和难度基线问题。

- [ ] **Step 2：重写 Week 0 五套题目并更新周导航**

按设计依次形成：复合筛选与 NULL／LIKE → 逻辑组合 → `LIMIT` 与逐行计算 → 多项整体聚合与空集 → 计算、排名和整体汇总综合。删除五套“本地验证”；不使用 `GROUP BY`、子查询或连接。

- [ ] **Step 3：重写 Week 1 五套题目并更新周导航**

按设计形成：子查询／连接／反连接／`HAVING` → 集合运算与条件分组 → 条件汇总与并列第一 → 双重预汇总与欠款 → 同年配对、并列最低与两年排名前二。消除每套开头的普通明细重置；不使用窗口函数或后续周 DDL。

- [ ] **Step 4：用临时参考实现验证完整结果**

从各套干净 setup 建库，执行两周所有查询参考实现，核对完整列、行、重复、NULL、排序和并列边界；若改数据，重复验证受影响套题并保留空集、0、同名和扇出案例。

Expected: 所有题目均有可执行且符合需求的参考结果；发现不可满足或题意歧义时修题或修数据，不修改测试来迁就错误。

- [ ] **Step 5：复查递进和作答保护**

逐项对照难度清单，确认下一套第 1 题接续上一套后半段，最后一套第 8 题为综合任务；比较作答哈希。

Expected: Week 0、1 清单全部满足，作答正文无差异。

## Task 3：调整 Week 2 类型、约束、建模与迁移题

**Files:**
- `sql-exercise/cs50-sql/week-2/practice/README.md`
- `sql-exercise/cs50-sql/week-2/practice/*/README.md`
- 必要时修改对应 `seed.sql`、`starter.sql`、`inspect.sql` 和 `probes/*.sql`
- 项目外：临时 DDL、迁移参考实现与探针结果

- [ ] **Step 1：确认红色基线**

检查六套仍存在“设计／探针之后接普通查询”的回落，并记录校园、订单和迁移套的具体位置。

- [ ] **Step 2：重写六套任务**

合并单纯导入、执行和观察步骤；按类型观察 → 单表约束 → 多对多与学期 → 合著与空关联 → 四表订单与整数分 → 保数据迁移推进。基本查询只作为设计或迁移验证的一部分，不引入触发器、视图或事务等后续主题。

- [ ] **Step 3：验证结构、约束和查询**

从空结构执行临时 `schema.sql`／`migration.sql`，导入固定数据，运行全部独立回滚探针及查询参考实现；每个新 SQLite 连接启用外键。核对组合主键、默认值、显式 NULL、整数分、空关联、迁移后外键和旧数据保持。

Expected: 全部合法操作成功、非法操作按题目拒绝，查询完整结果符合需求；迁移只执行一次的行为与题目说明一致。

- [ ] **Step 4：复查递进、README 和作答保护**

Expected: 六套各 8 题；无额外 README 板块；第 8 题为各套综合解释或验证；作答正文无差异。

## Task 4：调整 Week 3 连续写入与触发器题

**Files:**
- `sql-exercise/cs50-sql/week-3/practice/README.md`
- `sql-exercise/cs50-sql/week-3/practice/*/README.md`
- 必要时修改对应 `setup.sql`、CSV 或固定数据
- 项目外：临时完整状态序列参考实现

- [ ] **Step 1：确认红色基线**

记录仓库条件删除、传感器 `DROP TABLE`、维修普通查询三个回落点，以及套间入口问题。

- [ ] **Step 2：重写四套任务**

按设计把简单删除、删表和查询并入相应写入／验证任务；仓库突出冲突原子性和安全扣减，传感器突出连续清洗与最终核对，成员突出外键依赖和编号复用，维修突出三类触发器及软／物理删除组合。修正交叉题号引用。

- [ ] **Step 3：从干净数据库按 1～8 连续验证**

每套按 README 标明的重置方式执行完整操作链，核对每步数据变化、预期失败、触发器审计、软删除、外键级联和最终状态；传感器保留原 CSV 并正确删除中转表。

Expected: 状态序列无前置依赖断裂，失败步骤不会意外提交，最终结果与题目一致。

- [ ] **Step 4：复查递进和作答保护**

Expected: 四套均无独立简单操作造成的回落，作答正文无差异。

## Task 5：调整 Week 4 视图与分层查询题

**Files:**
- `sql-exercise/cs50-sql/week-4/practice/README.md`
- `sql-exercise/cs50-sql/week-4/practice/*/README.md`
- 必要时修改对应 `setup.sql`
- 项目外：临时视图、触发器、分层查询参考实现

- [ ] **Step 1：确认红色基线**

记录学习第 3→4 题、设备创建触发器后单纯执行、订单余额后简单筛选和临时视图回落。

- [ ] **Step 2：重写四套任务**

门诊保持视图分层；学习按每次提交等权 → 模块等权 → 模块内每人等权 → 综合筛选／临时报表；设备合并执行确认并增加条件写入路径；订单把简单筛选并入视图组合，以直接分层查询和依赖恢复形成综合挑战。只使用当周视图／CTE 与必要前周知识。

- [ ] **Step 3：验证视图结果与对象行为**

执行所有视图和分层查询，核对三种平均口径、无有效评分、并列、负余额和空关联；验证 `INSTEAD OF` 触发器、临时视图跨连接不可见、底表修改传播、视图依赖失效和恢复。

Expected: 对象创建、查询、写入、失败和恢复链均符合题目；无简单步骤独立占据难度台阶。

- [ ] **Step 4：复查递进和作答保护**

Expected: 四套最后一题均为综合应用，作答正文无差异。

## Task 6：调整 Week 5 索引、事务与并发题

**Files:**
- `sql-exercise/cs50-sql/week-5/practice/README.md`
- `sql-exercise/cs50-sql/week-5/practice/*/README.md`
- 必要时修改对应 `setup.sql` 或辅助脚本
- 项目外：临时计划、事务和双连接验证脚本

- [ ] **Step 1：确认红色基线**

记录包裹普通连接／视图观察、钱包余额边界、抢票非负约束的回落位置。

- [ ] **Step 2：重写四套任务**

按设计合并纯管理或普通查询步骤；图书突出索引形状与维护，包裹突出工作负载取舍，钱包突出提交／回滚／失败路径，抢票把非负约束并入条件扣减并以完整并发购买收尾。

- [ ] **Step 3：验证查询计划与完整状态序列**

用 `EXPLAIN QUERY PLAN` 核对索引用途和覆盖访问，不用一次耗时作结论；钱包从干净 setup 按 1～8 连续执行，重算各步骤余额；两个连接验证旧值覆盖、读写锁、未提交可见性、条件扣减、提交失败余留和最终持久性。

Expected: 索引服务目标查询，事务前置余额和日志一致，最终库存不为负且成功购买均有记录。

- [ ] **Step 4：复查递进和作答保护**

Expected: 无独立旧知识演示造成回落，作答正文无差异。

## Task 7：调整 Week 6 方言、路由与权限题

**Files:**
- `sql-exercise/cs50-sql/week-6/practice/README.md`
- `sql-exercise/cs50-sql/week-6/practice/*/README.md`
- 必要时同步修改 `setup.sql`、`setup-mysql.sql`、`setup-postgresql.sql` 和 `run-parameter.py`
- 项目外：三种方言的临时参考实现和验证结果

- [ ] **Step 1：确认红色基线**

记录交通卡视图回落、美术馆日期查询回落、海洋简单分组／单参数开场、行程无条件视图开场，以及第 7／8 题只有方言差异的问题。

- [ ] **Step 2：重写四套任务**

按设计将普通查询并入综合任务；海洋和行程从复合起点开始；MySQL 与 PostgreSQL 的后一任务增加明确结构、迁移、依赖或验证负担。保持前六题 SQLite、后两题 MySQL／PostgreSQL 的既有使用方式。

- [ ] **Step 3：验证三种方言与权限链**

SQLite 验证全部查询、视图、事务、参数和路由边界；MySQL 验证精确类型、存储过程、预处理语句和账号权限；PostgreSQL 验证枚举、日期迁移、索引计划和 `SET ROLE` 权限链。测试注入形参数只作为值，测试未知日期不丢行，撤权与清理完整。

Expected: 各题在指定方言中可执行，结果和预期拒绝一致；SQLite 结果不代替服务器验证。

- [ ] **Step 4：复查递进和作答保护**

Expected: 四套无简单开场或中段回落，第 8 题均有新增综合验证，作答正文无差异。

## Task 8：同步规范与学习背景，执行全量验收

**Files:**
- `规范.md`
- `学习背景.md`
- `sql-exercise/cs50-sql/week-*/practice/README.md`
- 项目外：最终验证报告、作答哈希对比

- [ ] **Step 1：同步当前规则与偏好**

在 `规范.md` 明确套级 README 只含表描述和题目需求，AI 拟题声明统一放周级入口；以复合起点和持续递进取代旧的“前几题只练一个语句”。在 `学习背景.md` 记录本次资料调整和 README 偏好，历史记录保留，进度仍按实际作答确认。

- [ ] **Step 2：运行全量结构检查**

Run: `python3 "$TMPDIR/cs50-sql-practice-progression/check_readmes.py"`.
Expected: PASS；7 周、32 套、每套 8 题，套级 README 无额外板块，Week 0 无 `GROUP BY`，周级声明与导航完整。

- [ ] **Step 3：执行全周难度清单复核**

逐套检查第 1 题与上一套后半段的衔接、第 2～8 题的新认知负担、最后题综合性，以及当周知识范围。特别确认所有红色基线点已消除。

Expected: 32 套均有明确检查结论；不能仅凭结构检查 PASS 宣称难度递进达标。

- [ ] **Step 4：重跑全部临时参考验证并核对作答哈希**

运行所有 SQLite 查询、DDL／探针、完整写入序列、视图行为、索引计划、事务／并发和可用的 MySQL／PostgreSQL 验证；比较全部作答载体哈希。

Expected: 无未解释失败；作答正文未被修改；临时参考实现未进入项目。

- [ ] **Step 5：检查最终差异**

Run: `git diff --check` 和 `git diff -- sql-exercise/cs50-sql 规范.md 学习背景.md docs/superpowers`。
Expected: 无空白错误；差异只包含本次题目、必要固定数据、导航、规范、背景和设计／计划文档，不包含参考实现或意外进度升级。
