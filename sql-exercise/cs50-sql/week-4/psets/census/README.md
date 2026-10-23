# Census Taker

## 问题背景（Problem to Solve）

你是尼泊尔政府的人口普查员，翻越山坡来到偏远村落，收集家庭、住户和人口资料。任务是在 `census.db` 中把普查记录组织为政府便于记录和统计的视图。`district` 是地区，`locality` 是地区内的地方行政单位；一个住户可以有多个家庭，不能把 `families` 与 `households` 当成同一口径。

## 练习文件（Distribution Code）

对应[官方题页](https://cs50.harvard.edu/sql/psets/4/census/)实际给出 [census.zip](https://cdn.cs50.net/sql/2024/x/psets/4/census.zip)。本目录已保留数据库与 4 个原样空白 SQL starter：`rural.sql`、`total.sql`、`by_district.sql`、`most_populated.sql`。SHA-256 见 [sources.json](sources.json)。

官方 Demo 是视频演示，本地操作见下方；题页的山景画是装饰素材，不影响作答，未复制入库。

## 数据库结构（Schema）

`census` 每行是一条地方行政单位的普查记录，共 753 行、8 列。

| 字段 | 含义 |
|---|---|
| `id` | 普查记录唯一编号 |
| `district` | 地区名称，不可空 |
| `locality` | 地区内的地方行政单位名称，不可空 |
| `families` | 家庭数，不可空 |
| `households` | 住户数，不可空；一户可能多个家庭 |
| `population` | 总人口数，不可空 |
| `male` | 登记为男性的人口数，不可空 |
| `female` | 登记为女性的人口数，不可空 |

## 作答要求（Specification）

每个文件写一条创建对应视图的 SQL。**四个视图必须相互独立，不能依赖先前创建的视图。** 总和不包含身份编号 `id`。除下面明确要求外，官方没有额外指定排序或条数限制。

### Rural

在 [rural.sql](rural.sql) 创建 `rural`。保留名称中含英文 `rural` 的乡村行政单位记录，条件针对 `locality`，不是查找 `district` 中的文字。视图按原表顺序保留全部 8 列，每行仍是一条普查记录。

### Total

在 [total.sql](total.sql) 创建 `total`。跨全部地区和地方行政单位求总和，一行代表全国统计。输出顺序：`families`、`households`、`population`、`male`、`female`，计算列必须使用这些名称。

### By District

在 [by_district.sql](by_district.sql) 创建 `by_district`。每行代表一个 `district`，汇总该地区全部记录。输出顺序：`district`、`families`、`households`、`population`、`male`、`female`，后五列为对应总和。

### Most Populated

在 [most_populated.sql](most_populated.sql) 创建 `most_populated`。每行仍代表一个地区，输出列与上一题完全相同，按汇总的 `population` **降序**。官方没有限定只取前几名，也没有规定人口相同时的次级顺序；不要误写成地方行政单位排名。

## 使用方式（Usage）

从本目录运行，复制原库；`census-work.db` 只在这里作答，不与其他题组混用：

```sh
cp census.db census-work.db
sqlite3 census-work.db
```

```text
PRAGMA foreign_keys = ON;
.read rural.sql
.schema rural
.headers on
.mode column
SELECT * FROM "rural" LIMIT 5;
```

修改定义后需先删除旧视图，再读取对应文件，例如 `DROP VIEW "rural";`。不会因改了 `.sql` 文件就自动替换数据库内的定义。原始库不创建答案视图。

## 自测（How to Test）

下面是**官方公开的自测线索**，不是 AI 新增题或预填答案：

- `rural` 应有 461 条记录，合计 2,229,834 个家庭。原文此处称 rural districts，但根据定义它数的是乡村地方行政单位，不是 `district` 去重数。
- `total` 全国住户总数应为 5,642,674。
- 用 `by_district` 按家庭数观察，家庭数第二少的地区是 `Mustang`，有 3,751 个家庭。
- `most_populated` 中人口最多的地区是 `Kathmandu`，其住户数为 275,806。

通过公开行数或总数仍不足以证明每列、分组和排序正确。检查独立性时，在新的原库副本中只读入一个文件再查询；不要让前题视图掩盖依赖。

## 来源与致谢（Acknowledgements）

数据来自 [Open Data Nepal](https://opendatanepal.com/)。题目归 CS50 / Harvard University，本文件按官方背景、结构、要求与自测整理为中文；[课程许可](https://cs50.harvard.edu/sql/license/)，[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
