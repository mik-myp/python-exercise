# -*- coding: utf-8 -*-
"""第 2 关参考答案：字段约束与自定义校验"""
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

def was_validation_error(fn):
    try:
        fn()
        return False
    except ValidationError:
        return True

# ================= 答案区 =================

class Product(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    price: float = Field(gt=0)
    stock: int = Field(default=0, ge=0)

class Student(BaseModel):
    name: str
    nickname: str | None = None

class UserSignup(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        return v.strip().lower()

class OrderItem(BaseModel):
    product: str
    qty: int = Field(ge=1)

class Order(BaseModel):
    order_id: str
    items: list[OrderItem]

class StrictLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str
    password: str

# ================= 检查区 =================
from typing import Callable

CHECKS: list[tuple[str, Callable[[], None]]] = []

def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco

@check("练习1: Field 约束")
def _():
    p = Product(name="键盘", price="99.9")
    assert p.price == 99.9 and p.stock == 0
    assert was_validation_error(lambda: Product(name="", price=1.0))
    assert was_validation_error(lambda: Product(name="x" * 21, price=1.0))
    assert was_validation_error(lambda: Product(name="键盘", price=0))
    assert was_validation_error(lambda: Product(name="键盘", price=1.0, stock=-1))

@check("练习2: Optional 字段")
def _():
    assert Student(name="小明").nickname is None
    assert Student(name="小明", nickname=None).nickname is None
    assert Student(name="小明", nickname="Xiao Ming").nickname == "Xiao Ming"

@check("练习3: field_validator 清洗 email")
def _():
    assert UserSignup(email="  A@B.COM  ").email == "a@b.com"

@check("练习4: 列表 + 嵌套模型")
def _():
    o = Order(order_id="A001", items=[
        {"product": "键盘", "qty": "2"},
        {"product": "鼠标", "qty": 1},
    ])
    assert o.items[0].qty == 2 and isinstance(o.items[0].qty, int)
    assert was_validation_error(lambda: Order(order_id="A002", items=[{"product": "坏数据", "qty": 0}]))

@check("练习5: extra='forbid'")
def _():
    assert StrictLogin(username="u", password="p").username == "u"
    assert was_validation_error(lambda: StrictLogin(username="u", password="p", admin=True))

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
        except ValidationError as e:
            first = str(e).strip().splitlines()
            print(f"  ❌ {name} — 校验没通过: {' / '.join(first[:2])}")
        except AssertionError as e:
            print(f"  ❌ {name} — {e}")
        except Exception as e:
            print(f"  💥 {name} — {type(e).__name__}: {e}")
    print("-" * 46)
    print(f"通过 {passed}/{len(CHECKS)}")

if __name__ == "__main__":
    run_all()
