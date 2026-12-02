# Meteorite Cleaning

最近更新：2026-12-02

## 问题背景

你是 NASA 的数据工程师，拿到一份地球历史陨石记录 CSV，需要将其导入 SQLite 并清洗为可供其他工程师直接分析的数据表（“Meteorite Cleaning”指数据清洗）。

## 数据库与文件

素材来自 [官方题目页](https://cs50.harvard.edu/sql/psets/3/meteorites/) 提供的 [meteorites.zip](https://cdn.cs50.net/sql/2024/x/psets/3/meteorites.zip)：

- `meteorites.csv`：45,716 条数据及 1 行表头，共 9 列，原始顺序为 `name,id,nametype,class,mass,discovery,year,lat,long`。不要修改原始 CSV 来替代清洗脚本。
- `import.sql`：本地作答脚本（含中文注释模板，官方原归档中为零字节）。

官方未提供初始 `.db`，由你在本地运行脚本创建 `meteorites.db`。

## 目标表结构

最终表名为 `meteorites`，必须保留以下 **8 列且严格按此顺序**。`nametype` 仅用于清洗筛选，不能出现在最终表中：

| 字段 | 含义 |
|---|---|
| `id` | 清洗后重新分配的唯一编号 |
| `name` | 陨石名称 |
| `class` | 按传统分类体系划分的陨石类别 |
| `mass` | 质量，单位为克 |
| `discovery` | `Fell`（目击坠落）或 `Found`（落地后发现） |
| `year` | 发现年份 |
| `lat` | 降落地点纬度 |
| `long` | 降落地点经度 |

## 题目要求

把 `meteorites.csv` 导入 `meteorites.db`，并将全部清洗逻辑写入 `import.sql`，使其能够从零重建目标库。

### 1. 空值处理

CSV 中的空白值必须转为 SQL `NULL`，不能留作空字符串，也不能用数字 `0` 代替。

`mass`、`year`、`lat`、`long` 均存在空值；原始 CSV 中这四列分别有 **131、291、7,315、7,315** 处空白（均为清洗前统计，非过滤后结果）。

### 2. 小数精度

所有小数值四舍五入到小数点后两位，例如 `70.4777` 变为 `70.48`。

`mass`、`lat`、`long` 含有小数；要求的是数值舍入，不要求文本显示必须补足两位零。

### 3. 排除无效类别

删除 `nametype` 精确等于 `'Relict'` 的所有记录。

注意不要把 `class` 误当成 `nametype`，两者含义不同；最终表中也不保留 `nametype`。

### 4. 排序规则

按 `year` 从早到晚升序；同一年内按 `name` 字母升序。年份应按数值比较，不要按未清洗的文本比较。

> **本地口径说明**：官方要求保留缺失年份但未单列其排位，本地采用 SQLite 默认升序（`NULL` 在非 `NULL` 之前，同为空年份时再按 `name` 升序）。表本身不保证读取顺序，此处的排序决定了下一步的新编号顺序，检查时仍应显式 `ORDER BY`。

### 5. 重新编号

按上述排序结果重新分配 `id`，从 `1` 开始递增。不能沿用原 CSV 中跳号的 `id`。

## 建议步骤

### 先导入中转表

官方建议先建表 `meteorites_temp`，再用 `.import` 导入（导入已有表时需跳过 CSV 首行表头）。`meteorites_temp` 是中转用途的普通表，不必使用 `TEMP TABLE`。

官方允许自定中转表列名；本地约定直接沿用 CSV 表头的 9 个原名并保持原顺序，避免导入时列错位。

### 在中转表清洗

将空值转换、精度舍入与删除 `Relict` 拆成可观察的步骤，每完成一步先查询确认，避免误改其他列。

### 转入最终表并清理

官方提示可用 `INSERT INTO ... SELECT ...` 配合 `ORDER BY` 将中转数据写入 `meteorites`（主键可自动分配）。确认无误后删除中转表 `meteorites_temp`。

## 本地使用与检验

从本目录执行（首次运行前确保 `meteorites.db` 不存在）：

```sh
sqlite3 -bail meteorites.db < import.sql
sqlite3 -header -column meteorites.db
```

若脚本中途报错，库里可能已包含部分成功执行的步骤。关闭连接后删除生成的 `meteorites.db` 再重新运行，切勿删除 CSV 或 `import.sql`。`.import` 中的路径相对于执行命令时的当前目录。

校验原始输入与库文件结构：

```sh
shasum -a 256 -c DATA-SHA256SUMS
sqlite3 -readonly meteorites.db '.schema meteorites'
sqlite3 -readonly meteorites.db 'PRAGMA integrity_check;'
```

`DATA-SHA256SUMS` 仅校验原始输入 CSV，`integrity_check` 仅检查数据库文件完整性；完成后还需逐项查询核对列顺序、空值、精度、过滤结果与新编号，并删库重跑确认脚本可重复构建。

## 来源与许可

- [官方完整题目](https://cs50.harvard.edu/sql/psets/3/meteorites/)
- [NASA Meteorite Landings](https://data.nasa.gov/dataset/meteorite-landings)（官方标注数据来源，本地保存课程 distribution 的固定版本）
- 题目原作归属 CS50 / Harvard University，遵循 [CC BY-NC-SA 4.0 课程许可](https://cs50.harvard.edu/sql/license/)；本页为本地中文整理（未收录官方装饰图）。
