# -*- coding: utf-8 -*-
"""
第 3 关：另外三种模式 TypeAdapter / validate_call / dataclass
=============================================================
最后一个练习是彩蛋：用 Pydantic 解析 LLM 的结构化输出，
提前预习你 AI 阶段每天要写的东西。
"""

from pydantic import BaseModel, TypeAdapter, ValidationError, validate_call
from pydantic.dataclasses import dataclass

# ---------- 概念演示（不用改） ----------
# TypeAdapter：不需要先定义类，直接校验"任意类型"
demo = TypeAdapter(list[int]).validate_json('["1", 2, "3"]')
print(f"演示: TypeAdapter 把 ['1', 2, '3'] 变成了 {demo}")
print()


# ---------- 辅助函数（不用改） ----------
def was_validation_error(fn):
    try:
        fn()
        return False
    except ValidationError:
        return True


# ================= 练习区 =================

# ---- 练习 1：TypeAdapter 校验顶层数组 ----
# 题目：创建 adapter，能把 JSON 数组解析成 list[int]
int_list_adapter = TypeAdapter(list[int])
nums_result = int_list_adapter.validate_json('["1", 2, "3"]')
dirty_array_json = '["1", 2, "3"]'

# ---- 练习 2：TypeAdapter 校验字典 ----
# 题目：创建 adapter，把 {"usd": "7.2", "cny": 1} 解析成 dict[str, float]
rate_result = TypeAdapter(dict[str, float]).validate_python({"usd": "7.2", "cny": 1})


# ---- 练习 3：validate_call 校验函数参数 ----
# 题目：给 clamp 加上 @validate_call 装饰器，
# 让它运行时真正校验参数类型（int 可以从数字字符串转换，非数字要报错）。
@validate_call
def clamp(n: int, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, n))


# TODO: 在 clamp 上方加装饰器（注意装饰器要放在 def 上面一行）


# ---- 练习 4：pydantic dataclass ----
# 题目：把 Point 改成 pydantic 的 dataclass（from pydantic.dataclasses import dataclass 已导入），
# 让它获得校验能力：x="1" 能转成 1，x="abc" 要报错。
@dataclass
class Point:  # TODO: 改成 @dataclass 装饰的写法
    x: int
    y: int


# ---- 练习 5（彩蛋）：解析 LLM 结构化输出 ----
# 场景：你在做 AI 应用，LLM 返回了一段 JSON（注意顶层数组！BASEMODEL 做不了，TypeAdapter 上）。
# 题目：
#   a) 定义 Movie 模型: title: str, year: int, tags: list[str]
#   b) 用 TypeAdapter 把 llm_output 解析成 list[Movie]
llm_output = """
[
  {"title": "流浪地球3", "year": "2027", "tags": ["科幻", "国产"]},
  {"title": "奥本海默",  "year": 2024,  "tags": []}
]
"""


class Movie(BaseModel):
    title: str
    year: int
    tags: list[str]


movies = TypeAdapter(list[Movie]).validate_json(llm_output)
# ================= 检查区（不要改） =================
from typing import Callable

CHECKS: list[tuple[str, Callable[[], None]]] = []


def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn

    return deco


@check("练习1: TypeAdapter 顶层数组 -> list[int]")
def _():
    assert int_list_adapter is not None, "还没写 adapter"
    assert nums_result == [1, 2, 3], f"应得到 [1, 2, 3]，现在是 {nums_result!r}"
    assert all(isinstance(n, int) for n in nums_result), "所有元素应是 int"


@check("练习2: TypeAdapter 字典 -> dict[str, float]")
def _():
    assert rate_result == {"usd": 7.2, "cny": 1.0}, (
        f"应得到 {{'usd': 7.2, 'cny': 1.0}}，现在是 {rate_result!r}"
    )


@check("练习3: validate_call 函数参数校验")
def _():
    assert clamp("120") == 100, "clamp('120') 应经过类型转换后夹到 100"
    assert clamp("50") == 50 and clamp("-5") == 0, "字符串参数应被转换并夹在范围内"
    assert was_validation_error(lambda: clamp("abc")), "非数字参数应报 ValidationError"


@check("练习4: pydantic dataclass 带校验")
def _():
    p = Point(x="1", y=2)
    assert p.x == 1 and isinstance(p.x, int), "dataclass 也应做类型转换"
    assert was_validation_error(lambda: Point(x="abc", y=2)), (
        "x='abc' 应报 ValidationError"
    )


@check("练习5(彩蛋): 解析 LLM 结构化输出")
def _():
    assert movies is not None, "还没写 movies"
    assert isinstance(movies, list) and len(movies) == 2
    assert all(isinstance(m, Movie) for m in movies)
    assert movies[0].year == 2027, "year '2027' 应被转成 int"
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
        print("🎉 毕业了！Pydantic 日常够用了，接下来回 FastAPI 主线。")


if __name__ == "__main__":
    run_all()
