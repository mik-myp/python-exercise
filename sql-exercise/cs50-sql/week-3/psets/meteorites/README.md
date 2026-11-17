# Meteorite Cleaning

最近更新：2026-11-17

## 问题背景

你是 NASA 的数据工程师，拿到一份地球历史陨石记录 CSV。需要将数据导入 SQLite，并清洗为其他工程师可分析的表；这里“清洗陨石”指清洗数据。

## 练习文件

文件来自 [官方题目](https://cs50.harvard.edu/sql/psets/3/meteorites/) 实际链接的 [meteorites.zip](https://cdn.cs50.net/sql/2024/x/psets/3/meteorites.zip)。本地文件如下：

- `meteorites.csv`：45,716 条数据及一行表头，9 列；不要修改源文件来代替清洗脚本。
- `import.sql`：可编辑的本地空白作答模板，含中文提示，未预填答案。官方归档中的同名文件为零字节。
- `sources.json`、`SHA256SUMS`：实际下载地址、日期、归档及逐文件哈希。

官方未提供初始 `.db`，由你在本地创建 `meteorites.db`。输入 CSV 列按原顺序为 `name,id,nametype,class,mass,discovery,year,lat,long`。

## 目标结构

最终表名为 `meteorites`，保留以下 **8 列，顺序如下**。`nametype` 仅供清洗时筛选，不能出现在最终表中。

| 字段 | 含义 |
|---|---|
| `id` | 清洗后重新分配的唯一编号 |
| `name` | 陨石的给定名称 |
| `class` | 按传统分类体系得到的陨石类别 |
| `mass` | 质量，单位为克 |
| `discovery` | `Fell` 或 `Found`；前者为被目击坠落，后者为落地后才发现 |
| `year` | 发现年份 |
| `lat` | 降落地点纬度 |
| `long` | 降落地点经度 |

## 作答要求

把 `meteorites.csv` 导入 `meteorites.db`，完成以下全部清洗。清洗写在 `import.sql` 中，使之可以从零重建目标库。

### 空值〔L2〕

CSV 的空白值必须成为 SQL `NULL`，不能留作空字符串，也不能用数字 0 代替。`mass`、`year`、`lat`、`long` 均存在空值。原始输入分别有 131、291、7,315、7,315 处空白；这是清洗前数量，不是过滤后结果。

### 小数精度〔L2〕

所有小数值四舍五入到小数点后两位，例如 `70.4777` 变成 `70.48`。`mass`、`lat`、`long` 有小数。要求的是数值舍入，不要求显示文本必须补足两个零。

### 排除无效类别〔L2〕

删除 `nametype` 为精确英文值 `Relict` 的全部记录。不要把 `class` 误当成 `nametype`，两者含义不同；最终也不保留 `nametype`。

### 排序〔L3〕

按 `year` 从早到晚；同一年按 `name` 字母升序。年份是数值，不应按未经清洗的文本比较。

本地澄清：官方要求保留缺失年份但未单独说明它们的位置；使用 SQLite 默认升序口径，NULL 在非 NULL 前，同为空年份时再按 `name`。**表本身不承诺读取顺序**；这里的排序影响后续编号，检查展示时也应显式排序。

### 重新编号〔L3〕

按上一条的排序重新赋 `id`，从 1 开始。不能沿用原 CSV 中有跳号的 `id`；新编号反映清洗后行的顺序。

## 建议步骤

### 先导入中转表

官方建议先定义 `meteorites_temp` 的结构，再用 `.import` 导入。首行是字段名，导入已存在的表时需要跳过它。

官方允许自定中转列名；**AI 代选**：直接采用 CSV 表头的九个原名，并保持相同顺序，避免列错位。这只固定命名，不预填建表、导入或清洗答案。`meteorites_temp` 是中转用途的普通表，不代表必须使用 TEMP TABLE。

### 在中转表清洗

将清洗拆为可观察的步骤，逐列检查空白与小数，排除 `Relict`。每做一步，先查询观察本步改变，避免误改其他列。

### 转入最终表

官方提示可以用 `INSERT INTO ... SELECT ...` 将中转数据写入最终表，并在 SELECT 中排序；主键可自动分配。检查后删除不再需要的中转表。

## 本地使用

从本目录执行，首次确保 `meteorites.db` 不存在：

```sh
sqlite3 -bail meteorites.db < import.sql
sqlite3 -header -column meteorites.db
```

若脚本出错，数据库可能已包含之前成功执行的部分步骤。关闭连接后删除**本套自己生成的** `meteorites.db`，再从零运行；不要删除 CSV 或作答。`.import` 的路径相对于命令运行目录。

## 自测

```sh
shasum -a 256 -c DATA-SHA256SUMS
sqlite3 -readonly meteorites.db '.schema meteorites'
sqlite3 -readonly meteorites.db 'PRAGMA integrity_check;'
```

`DATA-SHA256SUMS` 只检查保留的原始输入。`SHA256SUMS` 是官方归档成员的基线，只用于校验另行解压的原件。当前 `import.sql` 从加入中文提示起就不匹配官方空文件哈希；不要为匹配基线而清空模板或学习者作答。

逐项核对列顺序、空字符串、数值精度、过滤和新编号；重新建库再运行整份脚本确认可重复执行。`integrity_check` 只检查数据库结构完整性，不会判断题意。未写答案时空脚本执行成功，也不代表题目完成。

无需 check50 或 submit50；作答后可按指定目标请求检查，AI 只反馈问题，不覆盖 SQL。官方未设其他开放调查题，本地不添加虚构必做题套。

## 来源与致谢

- [官方完整题目](https://cs50.harvard.edu/sql/psets/3/meteorites/)
- [NASA Meteorite Landings](https://data.nasa.gov/dataset/meteorite-landings)：官方题目标注的数据来源；本地保存的是课程 distribution 的固定版本。
- CS50 / Harvard University；[课程许可](https://cs50.harvard.edu/sql/license/)。中文为本地学习整理。官方装饰图由 DALL·E 2 生成，本地未收录。
