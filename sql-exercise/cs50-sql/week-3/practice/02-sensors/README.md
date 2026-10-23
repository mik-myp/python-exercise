# 环境监测导入

**AI 拟题，8 题连续执行。** `setup.sql` 建好输入和目标结构，`readings.csv` 为固定数据，学习者负责导入、清洗和转存。读数单位统一为微克／立方米，0 是有效测量，缺测不能改成 0。

## 结构与身份

每条原始记录代表一座站点在某时刻的一次读数；同站点、同时间最多保留一条。最终只接受注册站点；输入中的 `EAST` 未注册，不能自行新增站点。

| 表 | 字段 | 含义 |
|---|---|---|
| `stations` | `id` | 站点主键 |
| `stations` | `code` | 唯一英文代码 |
| `stations` | `name` | 中文站名 |
| `raw_readings` | `station_code` | 原始站点代码，可能有空格或小写 |
| `raw_readings` | `sampled_at` | ISO 格式采样时间 |
| `raw_readings` | `concentration` | 原始读数字符串，可能为空 |
| `raw_readings` | `state` | 原始状态，`OK` 有效、`DROP` 丢弃 |
| `readings` | `id` | 自动生成的读数编号 |
| `readings` | `station_id` | 引用注册站点 |
| `readings` | `sampled_at` | 采样时间 |
| `readings` | `concentration` | 清洗后数值或 NULL |

## 使用与重置

```sh
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
sqlite3 -bail -cmd 'PRAGMA foreign_keys = ON;' practice.db < 1.sql
sqlite3 -bail -cmd 'PRAGMA foreign_keys = ON;' practice.db < 2.sql
```

初始 `stations` 3 行，两个读数表都是空表。自检输出 `ok` 只说明输入环境；本套按 1～8 题顺序执行。想重做中途题时重置，并重新运行之前题号。点命令用本地 sqlite3 CLI 执行，不是普通 SQL API。

## 第 1 题：导入已有中转表

在 `1.sql` 将 `readings.csv` 导入已经存在的 `raw_readings`，跳过表头，不手工逐行 INSERT。保持四个原始字段和值不变。随后查询原始数据总行数，别名 `raw_count`，1 行 1 列，导入后应有 10 条数据。

## 第 2 题：规范代码与状态

在 `2.sql` 将中转表 `station_code`、`state` 两列去除两端空格并统一为大写；只改这两列。随后输出去重的 `station_code, state` 组合，先代码升序、再状态升序，5 行 2 列。可使用当周课堂已演示的 TRIM、UPPER。

## 第 3 题：区分缺测与零

在 `3.sql` 仅把 `concentration` 的空字符串改成 NULL，不改有效的 `'0'`。随后输出 `sampled_at, station_code`，只列缺测记录，按时间升序，2 行 2 列；另查 `concentration = '0'` 的记录数，别名 `zero_count`，1 行 1 列。

## 第 4 题：剔除标记作废的数据

在 `4.sql` 删除中转表中 `state = 'DROP'` 的行。其余行保留，包括未知站点和缺测记录。随后按 `station_code` 分组，输出 `station_code, COUNT(*) AS row_count`，代码升序，3 行 2 列；中转表剩 8 行。

## 第 5 题：统一精度

在 `5.sql` 将中转表非 NULL 的 `concentration` 四舍五入到两位小数，NULL 保持 NULL。由于输入列是 TEXT，转回字符串显示时不强制补零；检查按数值比较。随后输出 `station_code, sampled_at, concentration`，按时间升序、代码升序，8 行 3 列。

## 第 6 题：映射身份后写入最终表

在 `6.sql` 用 INSERT SELECT，把状态为 `OK` 且代码能匹配 `stations` 的全部行转入 `readings`。用代码找站点编号，不能硬编码 NORTH／SOUTH 的编号；保留缺测为 NULL，目标 `id` 自动分配。插入输入按采样时间升序、站点代码升序。

随后查询目标表的 `id, station_id, sampled_at, concentration`，按 `id` 升序，6 行 4 列；不要修改中转表或站点表。

## 第 7 题：移除用完的中转表

在 `7.sql` 删除整个 `raw_readings` 表，保留最终数据、注册站点与原始 CSV。然后查询 `readings` 的记录数，别名 `reading_count`，1 行 1 列。用 `.schema` 观察中转表已经不存在；不能用清空表中数据代替删除表。

## 第 8 题：按站点核对样本范围

在 `8.sql` 输出所有注册站点的 `code, COUNT(readings.id) AS reading_count, COUNT(readings.concentration) AS measured_count, ROUND(AVG(readings.concentration), 2) AS avg_concentration`。按代码升序，3 行 4 列。

WEST 没有读数也必须出现；缺测记录计入读数条数，不计入有效测量数；有效值 0 参与平均，无有效测量时平均值保留 NULL。此题只查询，不改变数据。

## 验收

要求从头重建后按顺序运行，检查每一步的完整中转状态、字段及顺序。每题注明的行列数经临时参考实现验证；输出形状正确不代表内容必然正确。参考答案不随题目发布。
