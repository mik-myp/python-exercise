# Week 1 图片来源

最近更新：2026-11-17

图片来自 CS50 / Harvard University 的 [Week 1 官方课程笔记](https://cs50.harvard.edu/sql/notes/1/)。JPEG 文件与对应官方资源字节一致；五张 PNG 是官方 JPEG 的本地版本，完整 ER 图来自官方笔记 Mermaid。中文替代文字和图解为本地整理。

正文图片默认使用 640 × 360 显示区域；关系类型图和集合图以表格并排呈现，使用规范允许的 320 × 180 缩略尺寸，仍保持 16:9、`object-fit: contain` 且可点开原图。

| 本地图片 | 内容 | 原始资源 |
|---|---|---|
| [single-table-redundancy.jpg](single-table-redundancy.jpg) | 单表设计中同一作者资料随多本图书重复 | [p8.jpg](https://cs50.harvard.edu/sql/notes/1/images/p8.jpg) |
| [one-to-one.jpg](one-to-one.jpg) | 一对一关系 | [p10.jpg](https://cs50.harvard.edu/sql/notes/1/images/p10.jpg) |
| [one-to-many.jpg](one-to-many.jpg) | 一对多关系 | [p11.jpg](https://cs50.harvard.edu/sql/notes/1/images/p11.jpg) |
| [many-to-many.png](many-to-many.png) | 多对多关系 | [p12.jpg](https://cs50.harvard.edu/sql/notes/1/images/p12.jpg) |
| [crow-foot-symbols.png](crow-foot-symbols.png) | 乌鸦脚基本符号 | [p17.jpg](https://cs50.harvard.edu/sql/notes/1/images/p17.jpg) |
| [foreign-key-rating.jpg](foreign-key-rating.jpg) | 外键建立图书与评分的联系 | [p31.jpg](https://cs50.harvard.edu/sql/notes/1/images/p31.jpg) |
| [authored-junction.jpg](authored-junction.jpg) | `authored` 关联表表达作者与图书的多对多关系 | [p40.jpg](https://cs50.harvard.edu/sql/notes/1/images/p40.jpg) |
| [sea-lions-tables.jpg](sea-lions-tables.jpg) | 海狮和迁徙两张表 | [p69.jpg](https://cs50.harvard.edu/sql/notes/1/images/p69.jpg) |
| [sets-intersection.png](sets-intersection.png) | 作者与译者姓名的交集 | [p100.jpg](https://cs50.harvard.edu/sql/notes/1/images/p100.jpg) |
| [sets-union.png](sets-union.png) | 作者与译者姓名的并集 | [p102.jpg](https://cs50.harvard.edu/sql/notes/1/images/p102.jpg) |
| [sets-difference.png](sets-difference.png) | 作者减去译者的差集 | [p104.jpg](https://cs50.harvard.edu/sql/notes/1/images/p104.jpg) |
| [longlist-er.png](longlist-er.png) | 图书数据库完整 ER 图 | 官方笔记 [Entity Relationship Diagrams](https://cs50.harvard.edu/sql/notes/1/#entity-relationship-diagrams) 中的 Mermaid 图 |

保留原则：关系类型图用于理解业务数量；乌鸦脚与完整 ER 图用于读图；外键和关联表图用于理解编号如何承载关系；海狮表用于解释连接对象；集合图用于直观区分交集、并集和差集。官方课程中的逐步关系线、图书与评分的 ISBN 中间图、未展开的对称差图与上表重复或不适合本地复习节奏，因此不保留。

依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

[素材清单](sources.json)记录各本地文件的校验值和改编类型；来源页和课程许可见上文。
