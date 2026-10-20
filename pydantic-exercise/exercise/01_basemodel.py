# -*- coding: utf-8 -*-
"""
第 1 关：BaseModel 基础
=======================
玩法：把「练习区」里每个 TODO 补完，然后运行：
    python 01_basemodel.py
全部 ✅ 就过关，进入 02。
卡住了看 solutions/01_basemodel.py（先自己试 15 分钟再看！）
"""

from pydantic import BaseModel, ValidationError


# ---------- 概念演示（直接看，不用改） ----------
class DemoUser(BaseModel):
    name: str
    age: int


u = DemoUser(name="小明", age="18")  # 注意：传的是字符串！
print(f"演示: {u} | age 的类型变成了 {type(u.age).__name__}")
print()


# ---------- 辅助函数（不用改） ----------
def was_validation_error(fn):
    """执行 fn()，如果抛出 ValidationError 就返回 True"""
    try:
        fn()
        return False
    except ValidationError:
        return True


# ================= 练习区 =================


# ---- 练习 1：定义模型 + 脏数据自动转换 ----
# 题目：定义 Book 模型，包含三个字段：
#   title: str   pages: int   rating: float
# 然后用下面的「脏数据」创建实例（pages 和 rating 都是字符串）。
class Author(BaseModel):
    name: str
    country: str = "未知"


class Book(BaseModel):
    title: str
    pages: int
    rating: float
    language: str = "中文"
    author: Author | None = None


data = {"title": "流式Python", "pages": "320", "rating": "4.5"}
book = Book.model_validate(data)

# ---- 练习 2：默认值 + 必填字段 ----
# 题目：给 Book 增加第 4 个字段 language: str = "中文"（有默认值，可省略）。
# 修改上面 Book 的定义，然后这里不用写代码，检查区会自动测。

# ---- 练习 3：序列化三件套 ----
# 题目：用 book 完成：
#   a) book_dict  = book 转成的 dict
#   b) book_json  = book 转成的 JSON 字符串
#   c) book2      = 用 model_validate_json 把下面这段 JSON 解析成 Book
dirty_json = '{"title": "AI入门", "pages": 100, "rating": 4.8}'
book_dict = book.model_dump()
book_json = book.model_dump_json()
book2 = Book.model_validate_json(dirty_json)


# ---- 练习 4：嵌套模型 ----
# 题目：
#   a) 定义 Author 模型：name: str, country: str = "未知"
#   b) 给 Book 加一个可选字段 author: Author | None = None（这样练习1的数据不传 author 也能创建）
#   c) 用 nested_data 创建实例
# 修改上面 Book 的定义并在这里补全：
# Author 已在上方定义（练习 4 要求 Book 引用它，所以必须先定义）：
# class Author(BaseModel):
#     name: str
#     country: str = "未知"


nested_data = {
    "title": "全栈之路",
    "pages": 500,
    "rating": 4.9,
    "author": {"name": "张三"},  # 注意：没传 country
}
nested_book = Book.model_validate(nested_data)

# ---- 练习 5：读懂 ValidationError ----
# 题目：捕获 ValidationError，把第一条错误的 loc 和 type 记录下来。
first_loc = ()  # TODO: 元组，例如 ('pages',)
first_type = ""  # TODO: 字符串，例如 'int_parsing'
try:
    Book(title="x", pages="abc", rating=4.0)  # pages 传了没法转成 int 的值
except ValidationError as e:
    first_loc = e.errors()[0]["loc"]
    first_type = e.errors()[0]["type"]

# ================= 检查区（不要改） =================
from typing import Callable

CHECKS: list[tuple[str, Callable[[], None]]] = []


def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn

    return deco


@check("练习1: Book 模型定义 + 脏数据转换")
def _():
    assert book is not None, "还没写练习 1"
    assert isinstance(book, Book), "book 应该是 Book 的实例"
    assert book.title == "流式Python", "title 不对"
    assert book.pages == 320 and isinstance(book.pages, int), "pages 应被转成 int 320"
    assert book.rating == 4.5 and isinstance(book.rating, float), (
        "rating 应被转成 float 4.5"
    )


@check("练习2: 默认值 language + 必填校验")
def _():
    b = Book(title="t", pages=1, rating=4.0)
    assert b.language == "中文", "不传 language 时应得到默认值 '中文'"
    assert was_validation_error(lambda: Book(pages=1, rating=4.0)), (
        "缺 title 时应该报 ValidationError"
    )
    assert was_validation_error(lambda: Book(title="t", pages=1)), (
        "缺 rating 时应该报 ValidationError"
    )


@check("练习3: model_dump / model_dump_json / model_validate_json")
def _():
    assert book_dict is not None, "还没写 book_dict"
    assert isinstance(book_dict, dict) and book_dict["language"] == "中文"
    assert isinstance(book_json, str) and '"language"' in book_json, (
        "book_json 应是含 language 字段的 JSON 字符串"
    )
    assert book2 is not None and book2.title == "AI入门" and book2.pages == 100


@check("练习4: 嵌套模型 Author")
def _():
    assert nested_book is not None, "还没写 nested_book"
    assert nested_book.author.name == "张三", "嵌套的 author.name 不对"
    assert nested_book.author.country == "未知", "嵌套的 author.country 应取默认值"
    d = nested_book.model_dump()
    assert d["author"] == {"name": "张三", "country": "未知"}, (
        "model_dump 应把嵌套模型也转成 dict"
    )


@check("练习5: 读取 ValidationError 的错误详情")
def _():
    assert first_loc == ("pages",) or first_loc == ["pages"], (
        f"first_loc 应为 ('pages',)，现在是 {first_loc!r}"
    )
    assert first_type == "int_parsing", (
        f"first_type 应为 'int_parsing'，现在是 {first_type!r}"
    )


def run_all():
    print("=" * 46)
    print("01_basemodel.py 检查结果")
    print("=" * 46)
    passed = 0
    for name, fn in CHECKS:
        try:
            fn()
            print(f"  ✅ {name}")
            passed += 1
        except NotImplementedError:
            print(f"  ⬜ {name} — 还没完成")
        except ValidationError as e:
            first = str(e).strip().splitlines()
            print(f"  ❌ {name} — 校验没通过: {' / '.join(first[:2])}")
        except AssertionError as e:
            print(f"  ❌ {name} — {e}")
        except Exception as e:
            print(f"  💥 {name} — {type(e).__name__}: {e}")
    print("-" * 46)
    print(f"通过 {passed}/{len(CHECKS)}")
    if passed == len(CHECKS):
        print("🎉 全部通过！下一步: python 02_fields_validators.py")


if __name__ == "__main__":
    run_all()
