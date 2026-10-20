# -*- coding: utf-8 -*-
"""第 1 关参考答案：BaseModel 基础"""
from pydantic import BaseModel, ValidationError

# ---------- 概念演示 ----------
class DemoUser(BaseModel):
    name: str
    age: int

u = DemoUser(name="小明", age="18")
print(f"演示: {u} | age 的类型变成了 {type(u.age).__name__}")
print()

def was_validation_error(fn):
    try:
        fn()
        return False
    except ValidationError:
        return True

# ================= 答案区 =================

class Author(BaseModel):
    name: str
    country: str = "未知"

class Book(BaseModel):
    title: str
    pages: int
    rating: float
    language: str = "中文"           # 练习2: 默认值
    author: Author | None = None     # 练习4: 嵌套模型（可选）

data = {"title": "流式Python", "pages": "320", "rating": "4.5"}
book = Book(**data)                  # 练习1: 脏数据自动转换

book_dict = book.model_dump()        # 练习3a
book_json = book.model_dump_json()   # 练习3b
book2 = Book.model_validate_json('{"title": "AI入门", "pages": 100, "rating": 4.8}')  # 练习3c

nested_data = {
    "title": "全栈之路", "pages": 500, "rating": 4.9,
    "author": {"name": "张三"},
}
nested_book = Book(**nested_data)    # 练习4c

first_loc = None
first_type = None
try:
    Book(title="x", pages="abc", rating=4.0)
except ValidationError as e:
    first_error = e.errors()[0]      # 练习5
    first_loc = first_error["loc"]
    first_type = first_error["type"]

# ================= 检查区（与练习版相同） =================
from typing import Callable

CHECKS: list[tuple[str, Callable[[], None]]] = []

def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco

@check("练习1: Book 模型定义 + 脏数据转换")
def _():
    assert isinstance(book, Book)
    assert book.title == "流式Python"
    assert book.pages == 320 and isinstance(book.pages, int)
    assert book.rating == 4.5 and isinstance(book.rating, float)

@check("练习2: 默认值 language + 必填校验")
def _():
    b = Book(title="t", pages=1, rating=4.0)
    assert b.language == "中文"
    assert was_validation_error(lambda: Book(pages=1, rating=4.0))
    assert was_validation_error(lambda: Book(title="t", pages=1))

@check("练习3: model_dump / model_dump_json / model_validate_json")
def _():
    assert isinstance(book_dict, dict) and book_dict["language"] == "中文"
    assert isinstance(book_json, str) and '"language"' in book_json
    assert book2.title == "AI入门" and book2.pages == 100

@check("练习4: 嵌套模型 Author")
def _():
    assert nested_book.author.name == "张三"
    assert nested_book.author.country == "未知"
    assert nested_book.model_dump()["author"] == {"name": "张三", "country": "未知"}

@check("练习5: 读取 ValidationError 的错误详情")
def _():
    assert first_loc == ("pages",), f"first_loc 应为 ('pages',)，现在是 {first_loc!r}"
    assert first_type == "int_parsing", f"first_type 应为 'int_parsing'，现在是 {first_type!r}"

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
        print("🎉 全部通过！")

if __name__ == "__main__":
    run_all()
