-- 演示结果集的集合运算
-- 使用数据库 longlist.db

-- UNION：合并两个结果集并去除重复行
-- 查询所有作者，并用 author 标记其身份
SELECT 'author' AS "profession", "name" FROM "authors";

-- 查询所有译者，并用 translator 标记其身份
SELECT 'translator' AS "profession", "name" FROM "translators";

-- 将作者和译者合并到同一个结果集中
SELECT 'author' AS "profession", "name" FROM "authors";
UNION
SELECT 'translator' AS "profession", "name" FROM "translators";

-- INTERSECT：求交集（这里假定姓名能唯一标识一个人）
-- 查找既是作者又是译者的人
SELECT "name" FROM "authors"
INTERSECT
SELECT "name" FROM "translators";

-- 查询 Sophie Hughes 翻译的图书编号
SELECT "book_id" FROM "translated" WHERE "translator_id" = (
    SELECT "id" FROM "translators" WHERE name = 'Sophie Hughes'
);

-- 查询 Margaret Jull Costa 翻译的图书编号
SELECT "book_id" FROM "translated" WHERE "translator_id" = (
    SELECT "id" FROM "translators" WHERE name = 'Margaret Jull Costa'
);

-- 求两组图书的交集，查找两位译者都参与翻译的图书
SELECT "book_id" FROM "translated" WHERE "translator_id" = (
    SELECT "id" FROM "translators" WHERE name = 'Sophie Hughes'
)
INTERSECT
SELECT "book_id" FROM "translated" WHERE "translator_id" = (
    SELECT "id" FROM "translators" WHERE name = 'Margaret Jull Costa'
);

-- 求两组图书的交集，查找两位译者都参与翻译的图书
SELECT "title" FROM "books" WHERE "id" = (
    SELECT "book_id" FROM "translated" WHERE "translator_id" = (
    SELECT "id" FROM "translators" WHERE name = 'Sophie Hughes'
    )
    INTERSECT
    SELECT "book_id" FROM "translated" WHERE "translator_id" = (
        SELECT "id" FROM "translators" WHERE name = 'Margaret Jull Costa'
    )
);

-- EXCEPT：求差集（这里假定姓名能唯一标识一个人）
-- 查找出现在译者表、但未出现在作者表中的人
SELECT "name" FROM "translators"
EXCEPT
SELECT "name" FROM "authors";
