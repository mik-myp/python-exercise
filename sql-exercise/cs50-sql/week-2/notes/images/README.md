# Week 2 笔记图片来源

最近更新：2026-11-17

来源核对日期：2026-10-22。课程资料来自 CS50 / Harvard University 的 [Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)。图片用于解释冗余、表中一行的含义和关系；正文统一使用 640 × 360 的显示区域，等比适配、窄屏缩小，并可点开完整图片。

| 本地文件 | 来源及处理 | 使用理由 |
|---|---|---|
| [initial-subway-table.jpg](initial-subway-table.jpg) | [官方 table1.jpg](https://cs50.harvard.edu/sql/notes/2/images/table1.jpg)，原文件未改动 | 展示姓名、站名随事件重复出现，配合规范化的起点 |
| [riders-stations-types.jpg](riders-stations-types.jpg) | [官方 erdtypes.jpg](https://cs50.harvard.edu/sql/notes/2/images/erdtypes.jpg)，原文件未改动，由本说明提供对照入口 | 原图留白较大，在统一尺寸下文字偏小，保留供读者查看原始关系意图 |
| [riders-visits-stations.svg](riders-visits-stations.svg) | 根据上图、课堂 schema0～schema2 和多对多关系重绘，AI 中文整理 | 横向展示三张表及“每行含义”，箭头表示外键引用，不复刻原 ER 图的最低数量符号 |
| [cards-swipes-relations.jpg](cards-swipes-relations.jpg) | [官方 updatederd.jpg](https://cs50.harvard.edu/sql/notes/2/images/updatederd.jpg)，原文件未改动，由本说明提供对照入口 | 保留交通卡、刷卡、车站的原始关系意图，供核对 |
| [cards-swipes-stations.svg](cards-swipes-stations.svg) | 根据上图与课堂 schema7 重绘，AI 中文整理；完整字段及约束见正文 SQL | 横向突出刷卡事件的身份、动作、时间及金额，注记外键是否非空仍看声明 |

两张 SVG 是课程内容的教学改编，不冒充官方原图，也不承诺已在图中表达所有约束。箭头由关联记录指向对象，`N` 表示可以有多条关联记录；它本身不表示外键必须非空。正文只用图和建表语句解释结构，不要求先写入数据或学习额外的查询、检查语法。

未采用地铁线路地图、整数所占字节的细分图及与带类型图重复的早期 ER 图：前者不帮助解释本笔记中的表设计，后两者分别偏离当前复习重点或重复已有信息。

原图与本地改编采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，见 [CS50 SQL 课程许可](https://cs50.harvard.edu/sql/license/)。英文原图未翻译像素内容，中文说明、替代文字与图示重绘为本地整理。

[素材清单](sources.json)记录各本地文件的校验值和改编类型；来源页和课程许可见上文。
