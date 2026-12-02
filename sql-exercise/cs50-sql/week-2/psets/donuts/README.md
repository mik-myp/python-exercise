# Union Square Donuts：甜甜圈店数据库设计

[官方题目](https://cs50.harvard.edu/sql/psets/2/donuts/) · [Week 2 练习入口](../README.md)

## 问题背景

在 Boston、Brookline 和 Somerville 一带可以看到 Union Square Donuts 的店铺。假设店铺希望告别纸质收据、改用数据库管理日常经营，聘请你来完成数据库设计。

请在 [schema.sql](schema.sql) 中编写一组 SQL 建表语句实现以下需求。

> **文件说明**：本题没有官方 distribution 下载包、现成数据库或 SQL 模板。本目录已建好空白 [schema.sql](schema.sql)，`donuts.db` 在自行建库时生成，无需提交 ER 图。

## 设计要求

以下为官方需求：用 `CREATE TABLE` 等语句从零创建 SQLite 数据库，满足店铺经营需求并能表示全部示例数据。表数、表名、列名、类型、键和约束均由你设计。

### 原料（Ingredients）

记录制作甜甜圈用到的原料，原题列举了 flour（面粉）、yeast（酵母）、oil（油）、butter（黄油）以及多种 sugar（糖）。

店铺还需记录**每单位原料的采购价**（单位如 pound 磅、gram 克等），价格与计价单位必须明确对应，不能只存一个没有单位含义的数字。

### 甜甜圈（Donuts）

保存过去及现在供应的所有甜甜圈品种，每种至少记录：

- 名称
- 是否 gluten-free（无麸质；麸质是小麦等谷物中的一类蛋白质）
- 每个甜甜圈的售价
- 制作所用的全部原料（可按品种查询）

原题不要求记录每种原料的配方用量，也不要求计算营养成分、过敏原或单个甜甜圈的原料成本。

### 订单（Orders）

除到店购买外，顾客也可以线上下单。每张线上订单需记录：

- 订单号（用于内部追踪）
- 订单中的所有甜甜圈
- 下单顾客（官方允许假设每张订单只由一位顾客下单）

结合官方样例，**同一张订单可以包含多个品种，每个品种可以购买多个**，不能丢失购买数量。

### 顾客（Customers）

保存顾客的名和姓，并支持查看每位顾客的历史订单。订单历史需能找回每张订单及其具体内容，而不只是订单总数。

## 示例数据

以下为官方样例，你的设计必须能够表示全部信息（英文品种名和原料名保留原文）。

### 原料

- `Cocoa`（可可）：每 `1 pound` **$5.00**
- `Sugar`（糖）：每 `1 pound` **$2.00**

### 甜甜圈品种

- **`Belgian Dark Chocolate`**：非 gluten-free，每个 **$4.00**；原料：`Cocoa`、`Flour`、`Buttermilk`、`Sugar`。
- **`Back-To-School Sprinkles`**：非 gluten-free，每个 **$4.00**；原料：`Flour`、`Buttermilk`、`Sugar`、`Sprinkles`（装饰糖粒）。

> **注意**：`Buttermilk` 是酪乳，不是 `butter`（黄油），不要混为同一种原料。

### 订单与顾客

订单号 `1`，顾客 `Luis Singh`（名 `Luis`、姓 `Singh`），购买：

- `Belgian Dark Chocolate`：`3` 个
- `Back-To-School Sprinkles`：`2` 个

> **本地澄清**：原料采购单价（按原料单位计价）与商品售价（按个计价）是两种不同价格。原题未提供 `Flour`、`Buttermilk`、`Sprinkles` 的采购价及配方用量，无法也不要求推算原料成本。

## 本地验收场景

以下 12 项为本地自测场景，并非官方硬性要求。不限定表结构或查询写法，测试查询也无需写入 `schema.sql`；固定英文列名仅用作查询输出别名。

写入官方样例时，为避免缺失采购价临时猜值，本地测试补充：`Flour` 每磅 `$0.80`、`Buttermilk` 每磅 `$1.20`、`Sprinkles` 每磅 `$3.00`（均为测试值，非官方价格）。本地输出中原料单位统一写作 `pound`，金额均为美元并显示两位小数（库内用浮点数或整数美分均可）。

先完成 D1～D6，再按顺序累加补充测试数据完成 D7～D12。

### D1：已知采购单价可完整找回

仅查询官方明确给价的 `Cocoa` 与 `Sugar`，依次输出 `ingredient`、`unit`、`unit_price`，按 `ingredient` 升序；预期 **2 行、3 列**。核对单位与金额，勿将采购价混为商品售价。

### D2：商品名称、无麸质属性与售价

找回官方两个品种，依次输出 `donut`、`gluten_free`、`price`，按 `donut` 升序；预期 **2 行、3 列**。本地输出用 `0` 表示否、`1` 表示是（不限定库内编码方式）。

### D3：第一种甜甜圈的全部原料

找回 `Belgian Dark Chocolate` 的全部原料，输出一列 `ingredient`，按名称升序，每种原料只出现一次；预期 **4 行、1 列**。

### D4：第二种甜甜圈的全部原料

找回 `Back-To-School Sprinkles` 的全部原料，同样输出 `ingredient` 并按名称升序；预期 **4 行、1 列**。共用原料不能导致两个品种的配方互相覆盖或串联。

### D5：一张订单中的品种与数量

找回订单 `1` 的全部商品，依次输出 `donut`、`quantity`、`unit_price`（单个商品的售价，非原料采购价），按 `donut` 升序，每品种一行；预期 **2 行、3 列**。

### D6：订单数量与金额核对

仅统计订单 `1`，依次输出 `order_number`、`total_quantity`、`total_price`；预期 **1 行、3 列**。

本地口径：总数量为该单全部商品数量之和，总价为各品种数量乘单价后相加，不含税、配送费和折扣。测试期间商品售价保持不变，不要求设计历史价格快照或价格变更策略。

### D7：同一顾客拥有多张订单

补充订单 `2`，仍由同一位 `Luis Singh` 下单，购买 `1` 个 `Belgian Dark Chocolate`。

查询他的全部订单，依次输出 `order_number`、`total_quantity`、`total_price`，每单一行，按 `order_number` 升序；预期 **2 行、3 列**。第一张订单不能被覆盖（本场景不涉及同名不同人的顾客筛选）。

### D8：不同顾客的订单各归其主

补充虚构顾客 `Ada Lovelace`（名 `Ada`、姓 `Lovelace`）及其订单 `3`，购买 `1` 个 `Back-To-School Sprinkles`。

查询她的全部订单，依次输出 `order_number`、`total_quantity`、`total_price`，按 `order_number` 升序；预期 **1 行、3 列**；再确认 D7 仍为 Luis 的两张订单，不互相混淆。

### D9：保留过去销售的商品与订单

测试场景：不再新售 `Belgian Dark Chocolate`，仅保留它作为过去供应的品种（即停止为它下新单，而非删除历史商品记录）。再次按 D5 的列与排序查询订单 `1`，仍应返回 **2 行、3 列**，品种、数量和价格不能丢失。

（本项仅验证历史商品与订单可保留，不要求增加上架状态列或自动下架逻辑。）

### D10：加入无麸质品种

补充虚构品种 `Rice Flour Ring`：属于 gluten-free，每个 `$4.50`，含 `Rice Flour`、`Buttermilk`、`Sugar`。同时新增原料 `Rice Flour`（米粉），采购价每磅 `$0.90`（与 `Flour` 是两种不同原料）。

查询所有 gluten-free 品种，依次输出 `donut`、`price`，按 `donut` 升序；预期 **1 行、2 列**。无麸质属性直接保存，不要求从配方自动推断。

### D11～D12：完整性检查

- **D11**：执行 `PRAGMA foreign_key_check;`，预期 **0 行、4 列**（无输出）。
- **D12**：执行 `PRAGMA integrity_check;`，预期 **1 行、1 列**，值为 `ok`。

## 使用与自测

从项目根目录进入：

```sh
cd sql-exercise/cs50-sql/week-2/psets/donuts
sqlite3 donuts.db
```

在 SQLite 提示符中依次开启外键并加载脚本：

```sql
PRAGMA foreign_keys = ON;
```

```text
.bail on
.read schema.sql
.tables
.schema
```

修改设计后，建议在临时空库重建测试，命令见 [Week 2 练习入口](../README.md#使用方式)；也可使用 `DROP TABLE tablename` 删表。

自测时重点检查：原料能否共用、单张订单能否保存多品种及各自数量、同一顾客能否有多张订单，以及表结构是否充分规范化。官方未要求库存、付款、配送、配方用量、收据打印或多门店管理。

## 来源与许可

中文整理自 [CS50 / Harvard University 官方 Union Square Donuts 原题](https://cs50.harvard.edu/sql/psets/2/donuts/)。

原题参考 [Union Square Donuts 介绍](https://www.unionsquaredonuts.com/about)（未复制其商标图片；品种、原料与价格以题目样例为准，不代表门店当前菜单）。

题目及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；来源校验见 [sources.json](../sources.json)。
