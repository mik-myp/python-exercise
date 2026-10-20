# -*- coding: utf-8 -*-
"""第 3 关参考答案：TypeAdapter / validate_call / dataclass + LLM 彩蛋"""
from pydantic import BaseModel, TypeAdapter, ValidationError, validate_call
from pydantic.dataclasses import dataclass

def was_validation_error(fn):
    try:
        fn()
        return False
    except ValidationError:
        return True

# ================= 答案区 =================

int_list_adapter = TypeAdapter(list[int])
nums_result = int_list_adapter.validate_json('["1", 2, "3"]')

rate_result = TypeAdapter(dict[str, float]).validate_python({"usd": "7.2", "cny": 1})

@validate_call
def clamp(n: int, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, n))

@dataclass
class Point:
    x: int
    y: int

class Movie(BaseModel):
    title: str
    year: int
    tags: list[str]

llm_output = '''
[
  {"title": "流浪地球3", "year": "2027", "tags": ["科幻", "国产"]},
  {"title": "奥本海默",  "year": 2024,  "tags": []}
]
'''
movies = TypeAdapter(list[Movie]).validate_json(llm_output)

# ================= 检查区 =================
from typing import Callable

CHECKS: list[tuple[str, Callable[[], None]]] = []

def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco

@check("练习1: TypeAdapter 顶层数组 -> list[int]")
def _():
    assert nums_result == [1, 2, 3]
    assert all(isinstance(n, int) for n in nums_result)

@check("练习2: TypeAdapter 字典 -> dict[str, float]")
def _():
    assert rate_result == {"usd": 7.2, "cny": 1.0}

@check("练习3: validate_call 函数参数校验")
def _():
    assert clamp("120") == 100
    assert clamp("50") == 50 and clamp("-5") == 0
    assert was_validation_error(lambda: clamp("abc"))

@check("练习4: pydantic dataclass 带校验")
def _():
    p = Point(x="1", y=2)
    assert p.x == 1 and isinstance(p.x, int)
    assert was_validation_error(lambda: Point(x="abc", y=2))

@check("练习5(彩蛋): 解析 LLM 结构化输出")
def _():
    assert isinstance(movies, list) and len(movies) == 2
    assert all(isinstance(m, Movie) for m in movies)
    assert movies[0].year == 2027
    assert movies[0].tags == ["科幻", "国产"]

def run_all():
    print("=" * 46)
    print("03_typeadapter_and_more.py 检查结果")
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
