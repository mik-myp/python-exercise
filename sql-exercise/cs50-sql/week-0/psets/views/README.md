# 36 Views：富岳三十六景

最近更新：2026-11-17

[官方题目](https://cs50.harvard.edu/sql/psets/0/views/) · [Week 0 练习入口](../README.md)

## 问题背景（Problem to Solve）

1830～1832 年，日本画家葛饰北斋（Katsushika Hokusai）创作了描绘富士山不同景观的木版画系列《富岳三十六景》。富士山位于日本本州岛，系列中的知名作品包括 `Fine Wind, Clear Morning`（《凯风快晴》）和 `The Great Wave off Kanagawa`（《神奈川冲浪里》）。这一系列影响深远，同一时期的歌川广重（Utagawa Hiroshige）也创作了自己的富士山三十六景系列。

`views.db` 分别收录两位画家各 36 幅作品，共 72 幅。除了作品标题和作者，数据库还提供平均颜色、亮度、对比度和熵等常见的计算机图像分析指标。本套通过查询这些数据，观察画作的视觉特征与数值之间的联系。

这些指标在本题中的含义如下：

- **平均颜色**：分别累加图像各像素的红、绿、蓝通道值，再各自除以像素总数，得到平均颜色；数据库已保存计算结果。
- **亮度**：表示图像整体的明暗程度，范围为 0～1。纯黑图像为 0，纯白图像为 1。
- **对比度**：表示图像不同区域之间亮度差异的程度，范围为 0～1。值越高，明暗差异越明显，物体越容易从画面中突出。
- **熵**：衡量图像的随机性，常用于描述画面的复杂程度。按原题的说明，0 很低，10 已相当高；这不是规定熵只能取 0～10。

官方要求在本套与 Normals 中二选一，也可以都做。本套共 10 题，第 10 题原为自由探索，本地已提供 AI 拟题。

## 练习文件（Distribution Code）

本目录已准备好官方随题数据库和作答文件，无需重复下载或创建数据库。

| 文件 | 用途 |
|---|---|
| `views.db`（[缺失时恢复](../README.md#下载来源与数据库管理)） | 官方版画数据库，查询时使用 |
| `1.sql`～`10.sql` | 对应第 1～10 题的作答文件 |
| [schema.sql](schema.sql) | 从随题数据库导出的表结构，供查看，无需执行建表 |

在终端进入本目录后，运行 `sqlite3 -readonly views.db` 即可打开数据库。具体操作见下方[使用方法](#使用方法usage)。

## 数据库结构（Schema）

`views.db` 只有一张 `"views"` 表，每行记录一幅作品，以 `"id"` 唯一标识；没有需要连接的其他表。北斋与广重的作品存放在同一张表中，通过 `"artist"` 区分。

| 字段 | 中文含义 |
|---|---|
| `"id"` | 作品记录的唯一编号，即主键 |
| `"print_number"` | 作品在所属画家系列中的编号，不是整张表的唯一记录编号 |
| `"english_title"` | 英文标题 |
| `"japanese_title"` | 日文标题 |
| `"artist"` | 画家的姓氏标识；`Hokusai` 表示北斋，`Hiroshige` 表示广重 |
| `"average_color"` | 该幅图像的平均颜色，以十六进制颜色表示 |
| `"brightness"` | 图像整体亮度 |
| `"contrast"` | 图像明暗区域的对比度 |
| `"entropy"` | 衡量图像复杂程度的熵值 |

图像指标已计算并存入各字段，作答时直接查询，不需要读取图片或自行实现图像分析算法。

## 作答要求（Specification）

每个编号文件只写一条完整 SQL 查询，以分号结束，只返回回答该题所需的列。不要假设某幅作品的 `"id"` 是固定值，查询应在记录编号改变后仍能正确工作。题目没有规定排序时，不额外要求顺序；规定排序时，按题意执行。

### [1.sql](1.sql) 〔L1〕

并列显示每幅作品的日文标题和英文标题，供翻译时对照。

- 第 1 列为日文标题 `"japanese_title"`，第 2 列为英文标题 `"english_title"`。
- 包含两位画家的全部作品，不增加作者或编号等其他列。

### [2.sql](2.sql) 〔L2〕

列出北斋作品中，英文标题包含 `river`（河流）的作品的平均颜色。

- 作者 `"artist"` 使用英文值 `Hokusai`。
- 在英文标题 `"english_title"` 中查找 `river`，不要求标题与这个词完全相等。
- 只输出每幅符合条件的作品已记录的 `"average_color"`，不是再对多幅作品求一个平均颜色。

观察这些颜色是否带有一点蓝色；这一思考不要求额外输出 SQL 列。

### [3.sql](3.sql) 〔L2〕

统计北斋作品中，英文标题包含 `Fuji`（富士山）的作品数量。

- 作者 `"artist"` 使用英文值 `Hokusai`，在 `"english_title"` 中查找 `Fuji`。
- 只输出符合条件的作品总数。

虽然北斋的这些作品都以富士山为主题，但究竟有多少幅在标题里直接写出了 `Fuji`？

### [4.sql](4.sql) 〔L2〕

统计广重作品中，英文标题提到 `Eastern Capital`（东都）的作品数量。

- 作者 `"artist"` 使用英文值 `Hiroshige`。
- 在英文标题 `"english_title"` 中查找完整词组 `Eastern Capital`。
- 只输出符合条件的作品总数。

广重的作品创作于日本江户时代，标题中的东都指江户，即今天的东京。

### [5.sql](5.sql) 〔L2〕

找出北斋作品的最高对比度。

- 作者 `"artist"` 使用英文值 `Hokusai`，比较字段为 `"contrast"`。
- 只输出最高对比度数值，将结果列命名为 `Maximum Contrast`，精确保留大小写和空格。

思考：北斋作品中对比度最高的那幅，其对比度数值真的很高吗？

### [6.sql](6.sql) 〔L2〕

计算广重作品的平均熵。

- 作者 `"artist"` 使用英文值 `Hiroshige`，计算 `"entropy"` 的平均值。
- 将结果四舍五入到小数点后 2 位。
- 只输出这一结果，列名为 `Hiroshige Average Entropy`，精确保留大小写和空格。

### [7.sql](7.sql) 〔L3〕

列出广重亮度最高的 5 幅作品的英文标题。

- 作者 `"artist"` 使用英文值 `Hiroshige`。
- 按亮度 `"brightness"` 从高到低排列，只保留前 5 幅。
- 只输出英文标题 `"english_title"`。

可以对照维基百科的[广重作品列表](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji_(Hiroshige))，观察数值与画面的明亮程度是否一致。

### [8.sql](8.sql) 〔L2〕

列出北斋对比度最低的 5 幅作品的英文标题。

- 作者 `"artist"` 使用英文值 `Hokusai`。
- 按对比度 `"contrast"` 从低到高排列，只保留前 5 幅。
- 只输出英文标题 `"english_title"`。

可以对照维基百科的[北斋作品列表](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji)，观察数值与画面的明暗差异是否一致。

### [9.sql](9.sql) 〔L3〕

找出全部作品中亮度最高的一幅。

- 比较字段为 `"brightness"`，不限定作者。
- 依次输出英文标题 `"english_title"`、画家 `"artist"`。

### [10.sql](10.sql) 〔L3〕

官方要求自行提出一个关于版画的问题，并用一条 SQL 查询回答。查询必须：

- 使用 `AS` 重命名一列。
- 使用 `WHERE` 至少设置一个条件。
- 使用 `ORDER BY` 按至少一列排序。

本地采用下方已确认的[第 10 题：AI 拟题](#第-10-题ai-拟题)，在本题文件中完成。

### 第 10 题：AI 拟题

从 `"views"` 中找出**北斋作品中亮度至少为 0.5 的作品**，列出其中熵最高的 5 幅。

- 北斋对应 `"artist"` 中的英文值 `Hokusai`；亮度条件使用 `"brightness"`，包含 0.5。
- 依次输出英文标题 `"english_title"`、亮度 `"brightness"`、熵 `"entropy"`；将英文标题列命名为 `Print Title`。
- 按熵从高到低排列，熵相同时按英文标题升序排列。只返回前 5 行，无需舍入数值。

官方要求保留：使用 `AS` 重命名一列，使用 `WHERE` 至少设置一个条件，使用 `ORDER BY` 按至少一列排序。可以用 SQL 注释记录问题。

以上筛选条件、输出、排序和数量由 AI 拟定，并非官方固定题。已在本地数据库验证预期返回 **3 列、5 行**。请在 [10.sql](10.sql) 中自行完成查询。

## 使用方法（Usage）

在终端从仓库根目录进入本练习目录，并以只读方式打开数据库：

```sh
cd sql-exercise/cs50-sql/week-0/psets/views
sqlite3 -readonly views.db
```

进入 `sqlite>` 提示符后，可以查看表与结构，再执行某个作答文件：

```text
.tables
.schema views
.headers on
.mode column
.read 1.sql
.quit
```

将 `.read 1.sql` 中的文件名换为要测试的编号文件。`.read` 是 sqlite3 命令，不要把它写进作答 SQL 文件。

也可以在本练习目录的终端中运行查询，将结果保存为文本，方便查看或统计行数：

```sh
sqlite3 -readonly views.db < 1.sql > output.txt
```

`output.txt` 只是本地自测输出；重复运行上述命令会覆盖该文件。

## 本地自测（How to Test）

使用本目录提供的 `views.db`，各题的预期结果规模如下。第 1～9 题来自官方说明，第 10 题是 AI 拟题的本地验证值。

| 作答文件 | 预期列数 | 预期行数 |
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

行数不包含只显示列名的表头；聚合结果的“1 行”是结果行数，不表示统计值为 1。行列数一致只能辅助检查，仍需核对作者、标题匹配词、输出列、别名、舍入精度和排序。完成后可以通知 AI 读取作答文件检查，检查结果直接在对话中说明。

## 致谢与来源（Acknowledgements）

- 题目与官方练习文件来自 [CS50 SQL / Harvard University：36 Views](https://cs50.harvard.edu/sql/psets/0/views/)。本文按本地学习流程译写和整理，保留原题要求，并单独标明 AI 拟题。
- 官方注明，版画图像及标题取自维基百科的[北斋《富岳三十六景》](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji)与[广重《富士三十六景》](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji_(Hiroshige))条目；这些来源也可用于题目中的画面观察。
- 课程题目资料采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 许可，本中文改编采用相同许可；图片及其他第三方素材的许可应以其来源页面为准。
