# From the Deep

## 问题背景

你操纵虚构的远程潜艇 `AquaByte Explorer`，从海底持续收集观测，再把记录发送到海面多艘船上的分布式数据库。它每分钟可能发送数千条数据，且晚间和清晨更活跃。多艘船扩大存储容量，也带来数据该放在哪里、查询该找哪艘船的问题。

在 [answers.md](answers.md) 中分析三种分区方案的取舍。这里的 partitioning 是把不同记录分给不同船，**不是每艘船都保存全量副本**。假设一旦存入，就不再移动记录。

## Distribution Code

已从官方 [deep.zip](https://cdn.cs50.net/sql/2024/x/psets/6/deep.zip) 获取 `answers.md`，原样保留标题与三个 `TODO`。这是书面作业，没有官方数据库、SQL 文件或数据导入包。下方四张图从实际题目页下载到本地，非 Zip 内文件。

## Background 与固定观测

每条观测以精确到毫秒的时间戳为主键，格式为 `YYYY-MM-DD HH:MM:SS.SSS`。题目假定该键唯一；不要擅自为真实设备推断它永远不可能碰撞。

2023-11-01 当天只用以下六条记录作图示例；不是整个平台只有六条观测。

| 主键时间戳 |
|---|
| `2023-11-01 00:00:01.020` |
| `2023-11-01 00:00:02.320` |
| `2023-11-01 00:00:04.127` |
| `2023-11-01 00:00:05.042` |
| `2023-11-01 16:21:59.924` |
| `2023-11-01 17:12:34.983` |

<a href="images/observation-timestamps.jpg"><img src="images/observation-timestamps.jpg" alt="六条观测的完整毫秒级时间戳" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：每个蓝块表示一条观测。阅读前先判断这些记录主要集中于一天中的哪个时段，保留自己的判断，不在模板中预填结论。

## Random Partitioning

第一种方案：每条观测随机发送给 `Boat A`、`Boat B` 或 `Boat C`，每艘船被选中的概率相同。图表示一次具体分配，不能把恰好每船两条当作所有随机分配的必然结果。

<a href="images/random-partitioning.jpg"><img src="images/random-partitioning.jpg" alt="随机方案下六条观测在三艘船上的一次具体分配" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：在固定示意中，A 收到 `00:00:01.020`、`00:00:05.042`；B 收到 `16:21:59.924`、`00:00:02.320`；C 收到 `17:12:34.983`、`00:00:04.127`，日期均为 2023-11-01。

思考官方问题：

- 即使观测常集中在午夜至凌晨 1 点，长期来看是否可能均匀分散到三艘船？为什么？
- 查询午夜至凌晨 1 点的全部记录，应向全部船还是部分船发起查询？说明完整性依据。

在 `answers.md` 的 **Random Partitioning** 部分写 **2～3 句**，同时说明采用和不采用该方案的理由。官方网页下拉反馈是参考讲解，本地没有把它复制为答案。

## Partitioning by Hour

第二种方案按一天中的小时分船，每天沿用以下范围：

| 船 | 接收范围 |
|---|---|
| `Boat A` | 从 `00:00:00.000`（计入）至 `08:00:00.000`（不计入），即 0～7 时 |
| `Boat B` | 从 `08:00:00.000`（计入）至 `16:00:00.000`（不计入），即 8～15 时 |
| `Boat C` | 从 `16:00:00.000`（计入）至下一日 `00:00:00.000`（不计入），即 16～23 时 |

<a href="images/hour-partitioning.jpg"><img src="images/hour-partitioning.jpg" alt="按0至7时、8至15时、16至23时划分三艘船的观测" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：按图下方小时范围读路由规则，空框仍代表一艘可接收相应时段记录的船。

思考官方问题：

- 观测集中于午夜至凌晨 1 点时，三艘船的记录量是否可能均匀？为什么？
- 查询午夜至凌晨 1 点的全部记录，应向全部船还是部分船发起查询？依据是什么？

在 **Partitioning by Hour** 部分写 **2～3 句**，同时说明采用和不采用的理由。

## Partitioning by Hash Value

第三种方案先对时间戳求哈希值，再按值的范围分船。哈希函数是把输入计算成一个数的算法；本题保证**同一时间戳始终得到同一值**，并假定输出在 `0`～`1499`（包含两端）之间均匀分布。它不是按时间先后排序的编码。

官方给出的三个映射如下，不要把未提供的其他值当作可自行推算的事实：

| 输入时间戳 | 哈希值 |
|---|---:|
| `2023-11-01 00:00:01.020` | 45 |
| `2023-11-01 16:21:59.924` | 588 |
| `2023-11-01 00:00:04.127` | 1200 |

| 船 | 哈希值范围（两端均计入） |
|---|---|
| `Boat A` | 0～499 |
| `Boat B` | 500～999 |
| `Boat C` | 1000～1499 |

<a href="images/hash-partitioning.jpg"><img src="images/hash-partitioning.jpg" alt="按哈希值0至499、500至999、1000至1499分船的六条记录" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：每船框里的具体观测与随机图恰好相同，但本图的分配由确定性的哈希区间决定；不要把两种规则混为一谈。

思考官方问题：

- 观测常集中在午夜至凌晨 1 点时，数据是否可能均匀分散？为什么？
- 查询午夜至凌晨 1 点的全部记录，可能需要向全部船还是部分船查询？
- 若只查询准确发生于 `2023-11-01 00:00:01.020` 的一条观测，需要查询全部船还是部分船？可使用上面的已知映射推理。

在 **Partitioning by Hash Value** 部分写 **2～3 句**，同时说明采用和不采用的理由。

## 使用方式与自测

直接编辑 `answers.md` 的三个 `TODO`，保留官方英文小标题以便对应，每部分各 2～3 句中文即可。无须 SQL、数据库服务、check50 或 submit50。

自查：三段都兼顾写入分布、范围查询或点查询所需访问位置；理由与题目给定条件一致。不要仅写“好/不好”或只复述图中数量；不因额外工程细节而绕开三个具体方案。这里的开放分析已具有明确题目，无需另加 AI 题或预填答案。

本地澄清：原文“午夜至凌晨 1 点”用于思考访问位置；如以具体查询验证，可统一采用 2023-11-01 `00:00:00.000`（计入）至 `01:00:00.000`（不计入），本题六条记录没有端点冲突。本地说明不改变官方三段 2～3 句的要求。

## 来源与致谢

- [官方完整题目](https://cs50.harvard.edu/sql/psets/6/deep/)
- [真实远程潜水器 SuBastian](https://schmidtocean.org/technology/robotic-platforms/4500-m-remotely-operated-vehicle-rov/)
- [图片来源及许可](images/README.md)

题目及四张图归 CS50 / Harvard University；中文说明为本地整理，适用[课程许可](https://cs50.harvard.edu/sql/license/)及 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
