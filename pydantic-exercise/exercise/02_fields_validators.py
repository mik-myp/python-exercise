# -*- coding: utf-8 -*-
"""
第 2 关：字段约束与自定义校验
=============================
玩法同第 1 关：补完 TODO -> python 02_fields_validators.py -> 全 ✅ 过关
"""

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


# ---------- 概念演示（不用改） ----------
class DemoArticle(BaseModel):
    title: str = Field(min_length=2, max_length=50)  # 长度约束
    views: int = Field(default=0, ge=0)  # >= 0


a = DemoArticle(title="你好")
print(f"演示: {a}")
print()


# ---------- 辅助函数（不用改） ----------
def was_validation_error(fn):
    try:
        fn()
        return False
    except ValidationError:
        return True


# ================= 练习区 =================


# ---- 练习 1：用 Field 写约束 ----
# 题目：定义 Product 模型：
#   name:  str，长度 1~20
#   price: float，必须 > 0
#   stock: int，>= 0，默认 0
class Product(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    price: float = Field(gt=0)
    stock: int = Field(default=0, ge=0)


# ---- 练习 2：Optional 字段 ----
# 题目：定义 Student 模型：
#   name: str
#   nickname: str | None = None    （可以不传，也可以传 None）
class Student(BaseModel):
    name: str
    nickname: str | None = None


# ---- 练习 3：field_validator 自定义校验 ----
# 题目：定义 UserSignup 模型，email: str。
# 加一个 field_validator，把 email 两端空格去掉并转小写。
# 目标：" A@B.COM " 存进去之后变成 "a@b.com"
class UserSignup(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return value.strip().lower()


# ---- 练习 4：列表 + 嵌套模型 ----
# 题目：
#   OrderItem: product: str, qty: int（>= 1）
#   Order:     order_id: str, items: list[OrderItem]
class OrderItem(BaseModel):
    product: str
    qty: int = Field(ge=1)


class Order(BaseModel):
    order_id: str
    items: list[OrderItem]


# ---- 练习 5：禁止多余字段 ----
# 题目：给 StrictLogin 加 model_config = ConfigDict(extra="forbid")，
# 这样多传的字段（如 admin=True）会直接报错——FastAPI 里防乱传参数的常用招。
class StrictLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str
    password: str


# ================= 检查区（不要改） =================
from typing import Callable

CHECKS: list[tuple[str, Callable[[], None]]] = []


def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn

    return deco


@check("练习1: Field 约束（name 1~20 / price>0 / stock>=0 默认0）")
def _():
    p = Product(name="键盘", price="99.9")
    assert p.price == 99.9 and p.stock == 0, "price 应转成 float，stock 默认 0"
    assert was_validation_error(lambda: Product(name="", price=1.0)), "name 为空应报错"
    assert was_validation_error(lambda: Product(name="x" * 21, price=1.0)), (
        "name 超 20 字应报错"
    )
    assert was_validation_error(lambda: Product(name="键盘", price=0)), (
        "price=0 应报错（要求 > 0）"
    )
    assert was_validation_error(lambda: Product(name="键盘", price=1.0, stock=-1)), (
        "stock=-1 应报错"
    )


@check("练习2: Optional 字段")
def _():
    s1 = Student(name="小明")
    assert s1.nickname is None, "不传 nickname 应为 None"
    s2 = Student(name="小明", nickname=None)
    assert s2.nickname is None, "传 None 也应合法"
    s3 = Student(name="小明", nickname="Xiao Ming")
    assert s3.nickname == "Xiao Ming"


@check("练习3: field_validator 清洗 email")
def _():
    u = UserSignup(email="  A@B.COM  ")
    assert u.email == "a@b.com", f"email 应被清洗为 'a@b.com'，现在是 {u.email!r}"


@check("练习4: 列表 + 嵌套模型")
def _():
    o = Order(
        order_id="A001",
        items=[
            {"product": "键盘", "qty": "2"},  # 脏数据："2"
            {"product": "鼠标", "qty": 1},
        ],
    )
    assert o.items[0].qty == 2 and isinstance(o.items[0].qty, int)
    assert was_validation_error(
        lambda: Order(order_id="A002", items=[{"product": "坏数据", "qty": 0}])
    ), "qty=0 应报错"


@check("练习5: extra='forbid' 禁止多余字段")
def _():
    ok = StrictLogin(username="u", password="p")
    assert ok.username == "u"
    assert was_validation_error(
        lambda: StrictLogin(username="u", password="p", admin=True)
    ), "多传 admin 应报错"


def run_all():
    print("=" * 46)
    print("02_fields_validators.py 检查结果")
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
        print("🎉 全部通过！下一步: python 03_typeadapter_and_more.py")


if __name__ == "__main__":
    run_all()
