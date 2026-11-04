# Union Square Donuts：甜甜圈店数据库设计

[官方题目](https://cs50.harvard.edu/sql/psets/2/donuts/) · [Week 2 练习入口](../README.md)

## 问题背景（Problem to Solve）

在 Boston、Brookline 和 Somerville 一带，可以见到 Union Square Donuts 的店铺。假设这家甜甜圈店经营了一段时间，希望从纸质收据转为数据库，以服务更多顾客；你受聘设计它的日常经营数据库。

在 `donuts` 目录的 `schema.sql` 中编写一组 SQL 语句，完成这项设计。

## 练习文件（Distribution Code）

官方没有提供 distribution 下载包、现成数据库或官方 SQL 模板。本目录已代为创建空白 [schema.sql](schema.sql)，尚未创建 `donuts.db`。

本题没有给定 Schema，也没有要求提交 ER 图。

## 设计任务（Specification）

**官方要求**：从零创建 SQLite 数据库，用 `CREATE TABLE` 等语句实现店铺需求，并能表示全部样例。表名、列名、表数、类型、键及约束实现由你设计，原题没有固定查询或别名要求。

### 原料（Ingredients）

需要记录制作甜甜圈使用的原料。原题列举 flour（面粉）、yeast（酵母）、oil（油）、butter（黄油）和不同种类的 sugar（糖）。

店铺还想记录**每单位原料的采购价**，单位可以是 pound（磅）、gram（克）等。因此价格与“按什么单位计价”应能明确对应，不能只存一个没有单位含义的数字。

### 甜甜圈（Donuts）

需要保存过去及现在供应的甜甜圈品种。每种至少能表示：

- 名称。
- 是否 gluten-free（不含麸质；麸质是小麦等谷物中的一类蛋白质）。
- 每个甜甜圈的售价。
- 制作它所用的全部原料，能够按品种查询。

原题没有要求记录每种原料的配方用量，也没有要求推算营养成分、过敏原或单个甜甜圈的原料成本。

### 订单（Orders）

除了到店购买，也有顾客线上下单。数据库需要记录线上订单：

- 订单号，用于内部追踪。
- 订单中的所有甜甜圈。
- 下单顾客。官方允许假设每张订单只由一位顾客下单。

结合官方示例，**同一张订单可以包含多个品种，每个品种可以购买多个**。不能只记“有某种甜甜圈”，却丢失数量。

### 顾客（Customers）

需要保存顾客的名和姓，并能够查看这位顾客的历史订单。订单历史应能找回每张订单及其内容，而不仅是订单总数。

## 示例数据（Sample Data）

**官方要求：设计应能表示以下全部信息。英文品种名和原料名保留原文。**

### 原料示例

- `Cocoa`（可可）：采购价为每 `1 pound` **$5.00**。
- `Sugar`（糖）：采购价为每 `1 pound` **$2.00**。

### Belgian Dark Chocolate

`Belgian Dark Chocolate` 不属于 gluten-free，售价为每个 **$4.00**，含以下原料：

- `Cocoa`
- `Flour`
- `Buttermilk`
- `Sugar`

`Buttermilk` 指酪乳，不是 `butter`（黄油）；两者不要混为同一原料。

### Back-To-School Sprinkles

`Back-To-School Sprinkles` 不属于 gluten-free，售价为每个 **$4.00**，含以下原料：

- `Flour`
- `Buttermilk`
- `Sugar`
- `Sprinkles`（装饰糖粒）

### 订单示例

订单号为 `1`，顾客为 `Luis Singh`（名 `Luis`、姓 `Singh`），购买：

- `Belgian Dark Chocolate`，`3` 个。
- `Back-To-School Sprinkles`，`2` 个。

**本地澄清**：采购单价与商品售价是两种不同价格；前者按原料单位计价，后者按个计价。原题没有提供 `Flour`、`Buttermilk`、`Sprinkles` 的采购价，也没有配方用量，不能据样例算出原料总成本。

## 开放设计的具体验收（AI 拟题）

先在临时空库中写入官方样例。为避免为缺失采购价临时猜值，**AI 仅为测试补充**：`Flour` 每磅 $0.80、`Buttermilk` 每磅 $1.20、`Sprinkles` 每磅 $3.00。这些不是官方给出的真实采购价格。

本地输出的原料计价单位统一写作 `pound`，金额均为美元，显示到小数点后两位；不指定数据库必须使用浮点数还是整数美分。不同商品可以共用同一种原料，具体关联如何设计由你决定。

先完成 D1～D6，再按顺序增加后续 AI 数据。英文输出名仅为本地报告的别名，不要求用作物理列名；测试查询不必加入 `schema.sql`。

### D1：已知采购单价可完整找回〔L1〕

只查询官方明确给价的 `Cocoa` 与 `Sugar`，依次输出 `ingredient`、`unit`、`unit_price`，按 `ingredient` 升序；预期 **2 行、3 列**。核对价格的单位与金额，不能把单价误当商品售价。

### D2：商品名称、无麸质属性与售价〔L1〕

找回官方两个品种，依次输出 `donut`、`gluten_free`、`price`，按 `donut` 升序；预期 **2 行、3 列**。本地报告用 `0` 表示否、`1` 表示是，这是输出口径，不规定属性在库内的编码方式。

### D3：第一种甜甜圈的全部原料〔L1〕

找回 `Belgian Dark Chocolate` 的全部原料，输出一列 `ingredient`，按名称升序，每种原料只出现一次；预期 **4 行、1 列**。

### D4：第二种甜甜圈的全部原料〔L1〕

找回 `Back-To-School Sprinkles` 的全部原料，同样输出 `ingredient` 并按名称升序；预期 **4 行、1 列**。共用原料不能导致两个品种的配方相互覆盖或串联。

### D5：一张订单中的品种与数量〔L1〕

找回订单 `1` 的全部商品，依次输出 `donut`、`quantity`、`unit_price`，按 `donut` 升序，每个品种一行；预期 **2 行、3 列**。这里的 `unit_price` 是该商品每个的售价，不是原料采购价。

### D6：订单数量与金额核对〔L1〕

仅统计订单 `1`，依次输出 `order_number`、`total_quantity`、`total_price`，预期 **1 行、3 列**。

**AI 本地口径**：总数量为该单全部商品数量之和；总价按各品种数量乘单价后相加，不含税、配送费和折扣。测试期间商品售价保持不变，不要求设计历史价格快照或价格变更策略。

### D7：同一顾客拥有多张订单〔L2〕

**AI 增加**订单 `2`，仍由原来那位 `Luis Singh` 下单，购买 `1` 个 `Belgian Dark Chocolate`。

查询这位顾客的全部订单，依次输出 `order_number`、`total_quantity`、`total_price`，每单一行，按 `order_number` 升序；预期 **2 行、3 列**。第一张订单不能被覆盖；本情境不涉及同名不同人的顾客筛选。

### D8：不同顾客的订单各归其主〔L2〕

**AI 增加**顾客 `Ada Lovelace`（名 `Ada`、姓 `Lovelace`）及其订单 `3`，购买 `1` 个 `Back-To-School Sprinkles`。这是虚构测试顾客及订单。

查询她的全部订单，依次输出 `order_number`、`total_quantity`、`total_price`，按 `order_number` 升序；预期 **1 行、3 列**。再确认 D7 仍为 Luis 的两张订单，不能把不同顾客的历史混在一起。

### D9：保留过去销售的商品与订单〔L3〕

**AI 情境**：不再新售 `Belgian Dark Chocolate`，但保留它作为过去供应的品种。再次查询订单 `1`，按 D5 的列与排序输出；仍应为 **2 行、3 列**，品种、数量和价格不能丢失。

本项只检查历史商品和订单仍能表示，不要求增加上架状态列或执行自动下架功能。不再销售在此表示停止为它创建新订单，而不是删除历史商品记录。

### D10：加入无麸质品种〔L3〕

**AI 增加虚构品种** `Rice Flour Ring`，属于 gluten-free，每个 $4.50，含 `Rice Flour`、`Buttermilk`、`Sugar`。新增原料 `Rice Flour`（米粉）采购价为每磅 $0.90；它与 `Flour` 是两种不同原料。

查询所有 gluten-free 品种，依次输出 `donut`、`price`，按 `donut` 升序；预期 **1 行、2 列**。属性按给定测试信息保存，不要求程序从配方自动判断是否含麸质。

### D11～D12：完整性检查〔L2〕

- D11：`PRAGMA foreign_key_check;` 预期 **0 行、4 列**。
- D12：`PRAGMA integrity_check;` 预期 **1 行、1 列**，值为 `ok`。

以上 **12 项**已在 `/tmp` 中通过一种独立参考设计完成可实现性验证，行列数为 AI 拟题的本地验证值。仓库不提供参考 schema、插入语句或查询答案；官方样例之外的金额、顾客和商品均已明确标注为 AI 测试数据。

## 使用方式（Usage）

从项目根目录进入：

```sh
cd sql-exercise/cs50-sql/week-2/psets/donuts
sqlite3 donuts.db
```

在 SQLite 中先执行：

```sql
PRAGMA foreign_keys = ON;
```

再执行点命令：

```text
.bail on
.read schema.sql
.tables
.schema
```

官方提示 `DROP TABLE tablename` 可用于删表。设计改变时优先在临时空库重建，再写入样例检查，详见[本周入口](../README.md#使用方式usage)。

## 自测（How to Test）

官方强调，应自行判断设计能否满足店铺期望、有效保存全部示例，以及是否充分规范化。可使用本地 `sqlite3` 或可视化客户端完成上述 12 项检查，不只看建表是否报错或结果行数是否一致。

尤其检查原料是否能共用、订单是否能保存多个品种及其数量、顾客是否能有多张订单。官方没有要求库存、付款、配送、配方用量、收据打印或多门店管理，本地也不把它们加入必做范围。本题没有另列可选挑战。

## 来源与致谢（Acknowledgements）

中文根据 [CS50 / Harvard University 官方 Union Square Donuts 原题](https://cs50.harvard.edu/sql/psets/2/donuts/)整理；在线检查与提交流程改为本地练习。

原题链接至 [Union Square Donuts 的介绍](https://www.unionsquaredonuts.com/about)，并显示其店铺标志；本目录未复制该商标图片。甜甜圈、原料与价格均以题目样例为准，不代表店铺当前菜单或实际采购价。

题目及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。页面来源及校验见 [sources.json](../sources.json)。
