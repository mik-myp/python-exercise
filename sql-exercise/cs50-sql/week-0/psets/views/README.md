# 36 Views：富岳三十六景

最近更新：2026-12-02

[官方题目](https://cs50.harvard.edu/sql/psets/0/views/) · [Week 0 练习入口](../README.md)

## 问题背景

1830～1832 年，日本浮世绘画家葛饰北斋（Katsushika Hokusai）创作了描绘本州岛富士山不同景观的木版画系列《富岳三十六景》，代表作包括 `Fine Wind, Clear Morning`（《凯风快晴》）和 `The Great Wave off Kanagawa`（《神奈川冲浪里》）。同期的歌川广重（Utagawa Hiroshige）也创作了自己的富士山三十六景系列。

`views.db` 收录两位画家各 36 幅作品（共 72 幅），除标题与作者外，还保存了四项计算机图像分析指标：

- **平均颜色**：分别计算全图像素红、绿、蓝三通道均值后得到的颜色（库中已预计算）。
- **亮度**：画面整体明暗程度，范围 0～1（纯黑为 0，纯白为 1）。
- **对比度**：画面不同区域明暗差异程度，范围 0～1（越高则主体越突出）。
- **熵**：衡量图像随机性与视觉复杂度；按原题说明，0 很低、10 已相当高（不限定上限必须为 10）。

本套与 **Normals** 在官方安排中二选一（也可全部完成），共 10 题。

## 数据库与文件

| 文件 | 说明 |
|---|---|
| `views.db`（[缺失时恢复](../README.md#下载与数据库恢复)） | 官方版画数据库 |
| `1.sql`～`10.sql` | 对应第 1～10 题的作答文件 |
| [schema.sql](schema.sql) | 导出的表结构，供查阅，无需重复建表 |

操作命令见下方[本地运行](#本地运行)。

## 表结构

`views.db` 仅有一张表 `"views"`，每行记录一幅作品，北斋与广重的作品存放在同一张表中，通过 `"artist"` 区分。

| 字段 | 含义 |
|---|---|
| `"id"` | 作品记录唯一编号（主键） |
| `"print_number"` | 作品在所属画家系列中的序号（非全表唯一编号） |
| `"english_title"` | 英文标题 |
| `"japanese_title"` | 日文标题 |
| `"artist"` | 画家姓氏：`Hokusai`（北斋）或 `Hiroshige`（广重） |
| `"average_color"` | 十六进制表示的平均颜色 |
| `"brightness"` | 图像整体亮度 |
| `"contrast"` | 图像对比度 |
| `"entropy"` | 图像复杂度熵值 |

所有图像指标已预计算并存入对应列，直接查询即可。

## 题目要求

每题在对应编号 `.sql` 文件中写一条完整 SQL 查询并以分号结尾。不要硬编码 `"id"`，只返回要求的列；有排序要求时严格遵守，无要求时不额外限定顺序。

### [1.sql](1.sql)

并列显示全部作品的日文标题与英文标题，供翻译对照。

- 输出：第 1 列 `"japanese_title"`，第 2 列 `"english_title"`。
- 范围：包含两位画家的全部作品，不增加其他列。

### [2.sql](2.sql)

列出北斋作品中英文标题包含 `river`（河流）的作品的平均颜色。

- 筛选：`"artist"` 为 `Hokusai`，且 `"english_title"` 包含 `river`（不必完全相等）。
- 输出：仅返回每幅符合条件作品各自的 `"average_color"`（不是跨多幅求平均）。

> **观察**：这些颜色是否都带有一点蓝色？（延伸观察，无需额外输出列。）

### [3.sql](3.sql)

统计北斋作品中英文标题包含 `Fuji`（富士山）的作品数量。

- 筛选：`"artist"` 为 `Hokusai`，且 `"english_title"` 包含 `Fuji`。
- 输出：仅返回作品总数。

虽然整套作品都以富士山为主题，但其中究竟有多少幅在标题里直接写出了 `Fuji`？

### [4.sql](4.sql)

统计广重作品中英文标题提到 `Eastern Capital`（东都）的作品数量。

- 筛选：`"artist"` 为 `Hiroshige`，且 `"english_title"` 包含词组 `Eastern Capital`。
- 输出：仅返回作品总数。

广重创作于江户时代，标题中的“东都”指江户，即今天的东京。

### [5.sql](5.sql)

找出北斋作品的最高对比度。

- 筛选：`"artist"` 为 `Hokusai`，统计 `"contrast"` 的最大值。
- 输出：仅返回该数值，列名必须精确为 `Maximum Contrast`。

> **思考**：北斋对比度最高的作品，其对比度数值真的很高吗？

### [6.sql](6.sql)

计算广重作品的平均熵。

- 筛选：`"artist"` 为 `Hiroshige`，计算 `"entropy"` 平均值并四舍五入到小数点后 2 位。
- 输出：仅返回该结果，列名必须精确为 `Hiroshige Average Entropy`。

### [7.sql](7.sql)

列出广重亮度最高的 5 幅作品的英文标题。

- 筛选：`"artist"` 为 `Hiroshige`。
- 排序与数量：按 `"brightness"` 降序，取前 5 幅。
- 输出：仅返回 `"english_title"`。

可对照维基百科的[广重作品列表](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji_(Hiroshige))，观察数值与画面明亮程度是否吻合。

### [8.sql](8.sql)

列出北斋对比度最低的 5 幅作品的英文标题。

- 筛选：`"artist"` 为 `Hokusai`。
- 排序与数量：按 `"contrast"` 升序，取前 5 幅。
- 输出：仅返回 `"english_title"`。

可对照维基百科的[北斋作品列表](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji)，观察数值与画面明暗反差是否吻合。

### [9.sql](9.sql)

找出全部作品中亮度最高的一幅。

- 比较字段：`"brightness"`（不限定作者）。
- 输出：依次返回 `"english_title"`、`"artist"`。

### [10.sql](10.sql)

官方原题为开放探索题：自拟一个关于版画的问题并写出一条 SQL 查询，要求同时使用：

- `AS` 重命名至少一列；
- `WHERE` 设置至少一个条件；
- `ORDER BY` 按至少一列排序。

本地采用下方[第 10 题：AI 拟题](#第-10-题ai-拟题)，在 `10.sql` 中作答。

### 第 10 题：AI 拟题

找出**北斋作品中亮度至少为 0.5 的作品**，列出其中熵最高的 5 幅。

- 筛选：`"artist"` 为 `Hokusai`，且 `"brightness"` >= `0.5`。
- 输出：依次返回 `"english_title"`（重命名为 `Print Title`）、`"brightness"`、`"entropy"`，无需舍入数值。
- 排序与数量：按 `"entropy"` 降序，熵相同时按 `"english_title"` 升序；仅返回前 5 行（可用 SQL 注释记录问题）。

## 本地运行

进入本目录后以只读模式打开数据库：

```sh
cd sql-exercise/cs50-sql/week-0/psets/views
sqlite3 -readonly views.db
```

在 `sqlite>` 提示符中查看结构并执行作答文件（`.read` 是 sqlite3 点命令，不要写进 `.sql` 文件）：

```text
.tables
.schema views
.headers on
.mode column
.read 1.sql
.quit
```

也可以直接在终端导出结果（重复运行会覆盖 `output.txt`）：

```sh
sqlite3 -readonly views.db < 1.sql > output.txt
```

## 自测参考

第 1～9 题来自官方说明，第 10 题为本地 AI 拟题的验证结果。

| 作答文件 | 预期列数 | 预期数据行数 |
|---|---|---|
| [1.sql](1.sql) | 2 | 72 |
| [2.sql](2.sql) | 1 | 3 |
| [3.sql](3.sql) | 1 | 1 |
| [4.sql](4.sql) | 1 | 1 |
| [5.sql](5.sql) | 1 | 1 |
| [6.sql](6.sql) | 1 | 1 |
| [7.sql](7.sql) | 1 | 5 |
| [8.sql](8.sql) | 1 | 5 |
| [9.sql](9.sql) | 2 | 1 |
| [10.sql](10.sql) | 3 | 5（AI 拟题，本地验证） |

> **提示**：行数不含表头；聚合查询返回 1 行不代表结果为 `1`。请同步核对作者名、关键词匹配、别名、小数精度与排序。

## 来源与许可

- 原题与随题资料来自 [CS50 SQL / Harvard University：36 Views](https://cs50.harvard.edu/sql/psets/0/views/)，遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 许可，本中文译写版本采用相同许可。
- 官方注明版画图像及标题取自维基百科的[北斋《富岳三十六景》](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji)与[广重《富士三十六景》](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji_(Hiroshige))条目；图片及其他第三方素材许可请以其来源页面为准。
