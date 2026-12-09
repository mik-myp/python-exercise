# Memory v2 · 49：最小 Embedding 语义检索与固定窗口切块实验

最近更新：2026-12-09

在 [笔记 48](48-RAG基础原理：切块、Embedding与相似度度量.md) 打通第一性原理后，先不急着建向量表，我们用两个完全解耦的练习脚本把核心原语亲手跑通：
1. [practice/06_embedding_basics.py](../practice/06_embedding_basics.py)：通过 OpenAI 兼容协议真实调用批量 Embedding 模型，亲眼验证 `1024` 维向量与 `1.0` 归一化长度，并手写余弦相似度完成“字面零重合也能排第 1”的语义检索；
2. [practice/07_text_chunking.py](../practice/07_text_chunking.py)：独立于联网脚本的纯 Python 固定长度 + 重叠切块实现，毫秒级跑通全部边界断言。

---

## 1. OpenAI 兼容 `/v1/embeddings` 批量协议

Stage 2 调聊天模型用的是 `client.chat.completions.create(model=..., messages=...)`；调 Embedding 模型复用同一个 `openai` SDK，入口换成 `client.embeddings.create(...)`：

```python
resp = client.embeddings.create(
    model=EMBEDDING_MODEL,
    input=texts,  # 直接传 list[str]，一次 HTTP 请求批量算多条向量
)
```

返回对象 `resp` 的核心字段（对照前端 JSON）：

| 字段 | 类型与含义 | 注意点 |
|---|---|---|
| `resp.data` | 列表，每条对应输入中的一段文本 | 协议不保证一定按输入顺序返回，建议按 `item.index` 排一次序再取值 |
| `item.index` | 整数下标（`0, 1, 2...`） | 对应传入 `texts` 列表里的原始位置 |
| `item.embedding` | `list[float]`（如 `bge-m3` 固定 1024 个小数） | 该段文本的语义向量 |
| `resp.usage.prompt_tokens` | 整数 | 本次批量输入的 token 总消耗（Embedding 不生成文本，没有 completion tokens） |

**批量调用的意义**：如果要算 1 条提问 + 5 条笔记的向量，拼成 `[query, *notes]` 一次性传给 `input`，只需 **1 次 HTTP 往返**，而不是串行发 6 次网络请求。

---

## 2. 共享配置增量（`practice/config.py`）

在原有 `practice/config.py` 上新增读取 `LLM_EMBEDDING_MODEL`（对应 `.env.example` 示例配置，本地使用硅基流动通过 `magpie` 统一网关调用 `siliconflow/Pro/BAAI/bge-m3`）。完整源码见 [practice/config.py](../practice/config.py)：

```python
# ... 前序导入与 BASE_URL / API_KEY / MODEL 读取略
EMBEDDING_MODEL = os.getenv("LLM_EMBEDDING_MODEL", "")

if not BASE_URL or not API_KEY or not MODEL or not EMBEDDING_MODEL:
    raise RuntimeError(
        "请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL 和 LLM_EMBEDDING_MODEL"
    )
```

---

## 3. 实验一：批量 Embedding 与余弦相似度检索

完整源码见 [practice/06_embedding_basics.py](../practice/06_embedding_basics.py)：

```python
import math

from openai import OpenAI
from practice.config import API_KEY, BASE_URL, EMBEDDING_MODEL


def embed_texts(texts: list[str]) -> list[list[float]]:
    """批量将文本列表转为向量列表，保证返回顺序与输入 texts 一一对应。"""
    # 空列表直接早退，避免白发一次 HTTP 请求（且很多厂商会直接报 400）
    if not texts:
        return []

    result: list[list[float]] = []

    with OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:
        resp = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=texts,
        )
        # 返回对象 response 里最关键的结构（对比前端 JSON）：
        #   response.data：列表，每一项 item 有两个字段：
        #     item.index：对应你输入列表的第几个下标（0, 1, 2...）
        #     item.embedding：一串浮点数 list[float]
        # response.usage.prompt_tokens：本次一共消耗了多少 token（没有 completion，因为 Embedding 不生成文本）。

        vectors_data = sorted(resp.data, key=lambda item: item.index)

        for item in vectors_data:
            result.append(item.embedding)

        print(f"token 消耗：{resp.usage.prompt_tokens}")

        return result


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """计算两个等长向量的余弦相似度，范围 [-1.0, 1.0]，越大越相似。"""
    # 余弦相似度公式：箭头 A 和 箭头 B 的点积 ÷ (箭头 A 的长度 × 箭头 B 的长度)

    # 不同模型/维度不能进行混算（比如 1024 维和 1536 维混在一起会鸡同鸭讲）
    if len(a) != len(b):
        raise ValueError("向量维度不一致")

    # 点积：对应位置相乘再相加（类似 JS 的 a.reduce((acc, x, i) => acc + x * b[i], 0)）
    dot = sum(x * y for x, y in zip(a, b))
    # 长度（L2 范数）：各维平方求和再开根号；归一化后的向量长度约等于 1.0
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    # 防除零边界：零向量没有方向，直接返回 0.0，避免 ZeroDivisionError
    if norm_a == 0 or norm_b == 0:
        return 0.0

    # 余弦（注意计算优先级：分母漏括号会算成 (dot / norm_a) * norm_b）
    cosine = dot / (norm_a * norm_b)

    return cosine


if __name__ == "__main__":
    print("===== 1. embed_texts：亲眼看真实向量与归一化长度 =====")
    texts = ["数据库索引能加速查询", "红烧肉要小火慢炖", "Python 异步编程"]

    vectors = embed_texts(texts)

    print(f"向量条数：{len(vectors)}")
    print(f"第 1 条向量的维度：{len(vectors[0])}")
    print(f"第 1 条向量的前 5 个数字：{vectors[0][:5]}")
    print(f"第 1 条向量的长度：{math.sqrt(sum(x * x for x in vectors[0]))}")

    print("\n===== 2. cosine_similarity =====")
    notes = [
        "刻意练习的核心是走出舒适区，针对薄弱环节做高频反馈训练。",
        "在 PostgreSQL 中，给高频查询条件建立 B-Tree 索引可以避免全表扫描。",
        "红烧肉先冷水下锅焯水去腥，再小火慢炖四十分钟才会入口即化。",
        "《深度工作》建议关闭手机推送通知，每天预留 90 分钟不受打扰的专注块。",
        "遇到错误码 ERR_PG_23505 时，说明触发了数据库唯一约束冲突，需要先回滚事务。",
    ]
    query = "想提升一项能力，为什么不能只反复练自己已经很熟练的部分？"

    texts = [query, *notes]
    vectors = embed_texts(texts)

    query_vector = vectors[0]  # query 的向量
    notes_vectors = vectors[1:]  # notes 的向量

    result: list[dict[str, float | str]] = []

    # 用 zip 直接把每条笔记和对应向量配对
    for note, notes_vector in zip(notes, notes_vectors):
        score = cosine_similarity(query_vector, notes_vector)

        result.append({"score": score, "note_content": note})

    result = sorted(result, key=lambda item: float(item["score"]), reverse=True)

    print(f"提问：{query}")
    for rank, item in enumerate(result, start=1):
        print(f"  第 {rank} 名 | 相似度 {item['score']:.4f} | {item['note_content']}")
```

### 实测运行现象

在 `memory-sqlalchemy` 目录执行 `uv run python -m practice.06_embedding_basics`：

```text
===== 1. embed_texts：亲眼看真实向量与归一化长度 =====
token 消耗：27
向量条数：3
第 1 条向量的维度：1024
第 1 条向量的前 5 个数字：[-0.011867125518620014, 0.007277010940015316, -0.0650826022028923, 0.02806313894689083, -0.026122603565454483]
第 1 条向量的长度：1.0000000264131494

===== 2. cosine_similarity =====
token 消耗：152
提问：想提升一项能力，为什么不能只反复练自己已经很熟练的部分？
  第 1 名 | 相似度 0.6465 | 刻意练习的核心是走出舒适区，针对薄弱环节做高频反馈训练。
  第 2 名 | 相似度 0.4774 | 《深度工作》建议关闭手机推送通知，每天预留 90 分钟不受打扰的专注块。
  第 3 名 | 相似度 0.4391 | 在 PostgreSQL 中，给高频查询条件建立 B-Tree 索引可以避免全表扫描。
  第 4 名 | 相似度 0.4009 | 遇到错误码 ERR_PG_23505 时，说明触发了数据库唯一约束冲突，需要先回滚事务。
  第 5 名 | 相似度 0.3021 | 红烧肉先冷水下锅焯水去腥，再小火慢炖四十分钟才会入口即化。
```

**亲眼看到的 3 个关键事实**：
1. `Pro/BAAI/bge-m3` 返回的向量长度为 `1.000000026...`（32 位浮点微弱误差），直接实证它默认已做 **L2 归一化**；
2. 提问与第 1 名几乎零重合关键词，SQL `LIKE` 必挂，但向量检索以 **`0.6465`** 断层排第 1，甩开第 2 名近 `0.17`；
3. 风马牛不相及的“红烧肉”相似度仍有 **`0.3021`**（而不是 `0.0`），验证了高维中文向量基线不为零的现象。

---

## 4. 实验二：零联网固定窗口切块脚本

把纯 Python 切块逻辑拆成独立脚本（而不是塞进 `06_embedding_basics.py`），这样反复调试切片边界时**零联网、零 token 消耗、毫秒跑完**。

完整源码见 [practice/07_text_chunking.py](../practice/07_text_chunking.py)：

```python
def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """按固定长度与重叠窗口切分文本，返回非空文本块列表。"""
    # 1. 参数防死循环守卫（放在最前面，哪怕传入空文本也要拦住非法配置）：
    #    如果 chunk_overlap >= chunk_size，步长 step <= 0，下面 while 循环会原地踏步卡死
    #    注意：抛异常用 raise，不能写成 return ValueError(...)（那样只会把异常对象当普通值返回）
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("参数非法：要求 chunk_size > 0 且 0 <= chunk_overlap < chunk_size")

    # 2. 去掉首尾空白；纯空白文本直接早退返回空列表
    cleaned = text.strip()
    if not cleaned:
        return []

    # 窗口每次向右滑动的距离（例如块宽 4、重叠 1 -> 每次前进 3 格）
    step = chunk_size - chunk_overlap
    start_index = 0
    chunks: list[str] = []

    while start_index < len(cleaned):
        # 每轮由 start_index 现算 end_index，只维护 1 个起点变量，避免同步加 step 时放错顺序
        end_index = start_index + chunk_size

        # 步骤 1：先切下并吃掉这一块（用新变量 chunk 接住，绝不能写 cleaned = cleaned[...] 把全文覆盖掉！）
        # 只保留非空块，防止原文中间夹了大段连续空格/换行时切出纯空白块
        chunk = cleaned[start_index:end_index].strip()
        if chunk:
            chunks.append(chunk)

        # 步骤 2：夹在“吃下本块”和“挪动窗口”正中间检查是否见底！
        #   - 放 append 前面：最后一块（如 "GHIJ"，end=10）还没来得及收进去就被 break 吞了
        #   - 放 start += step 后面：提前把下一轮起点挪大了，同样会把最后一块吞了
        #   - 放这里：刚吃下最后一块就停，彻底杜绝下一轮切出多余碎尾巴（如孤零零的 "J"）
        if end_index >= len(cleaned):
            break

        # 步骤 3：还没见底，窗口向右滑动一个步长
        start_index += step

    return chunks


if __name__ == "__main__":
    # 1. 常规滑动窗口 + 见底 break 防碎尾巴（不 break 会多出第 4 块 "J"）
    assert split_text("ABCDEFGHIJ", chunk_size=4, chunk_overlap=1) == [
        "ABCD",
        "DEFG",
        "GHIJ",
    ]
    # 2. 原文比 chunk_size 还短：切 1 块后 end=10 >= 3 直接停下
    assert split_text("短文本", chunk_size=10, chunk_overlap=2) == ["短文本"]
    # 3. 纯空白文本：早退返回空列表
    assert split_text("   \n ", chunk_size=4, chunk_overlap=1) == []

    # 4. 真实中文长句（len=40，块宽 20、重叠 8、步长 12 -> 下标 0:20、12:32、24:44）
    note = "在读《深度工作》时我记下：关闭所有手机通知，每天留出 90 分钟不受打扰的时间。"
    note_chunks = split_text(note, chunk_size=20, chunk_overlap=8)
    assert note_chunks == [
        "在读《深度工作》时我记下：关闭所有手机通",
        "：关闭所有手机通知，每天留出 90 分钟",
        "留出 90 分钟不受打扰的时间。",
    ]

    # 5. 非法参数防死循环自检：overlap == chunk_size 必须抛 ValueError
    try:
        split_text("ABCDEF", chunk_size=4, chunk_overlap=4)
        raise AssertionError("预期抛出 ValueError，但没有抛出")
    except ValueError as err:
        print(f"非法参数成功拦截：{err}")

    print("中文长句切块结果：")
    for idx, chunk in enumerate(note_chunks, start=1):
        print(f"  块 {idx}（{len(chunk)} 字）：{chunk}")
    print("全部切块断言通过！")
```

---

## 5. 30 秒速查 Q&A

### Q1：为什么调 `client.embeddings.create` 后要按 `item.index` 排一次序？

虽然多数厂商默认按输入顺序返回 `resp.data`，但 OpenAI 协议并不强保证顺序；加上 `sorted(resp.data, key=lambda item: item.index)`（记得接住返回值！）能确保每条向量与原文本严格一一对应。

### Q2：为什么 `cosine_similarity` 一定要用未归一化假数据自测？

因为主流 Embedding 模型默认输出长度为 `1.0` 的归一化向量，像 `dot / norm_a * norm_b` 这种分母漏括号的 Bug 会被 `norm_b ≈ 1.0` 完美掩盖；只有拿 `[3, 0]` 和 `[10, 0]` 这种长度不为 `1` 的假数据测试才能立刻照出原形。

### Q3：写滑动窗口切块时，`if end_index >= len(cleaned): break` 应该放在哪里？

夹在 `chunks.append(chunk)` 之后、`start_index += step` 之前。放前面会吞掉最后一块，完全不写会在末尾多切出一块毫无意义的碎尾巴。

### Q4：为什么把 `07_text_chunking.py` 和 `06_embedding_basics.py` 拆成两个脚本？

切块是纯本地 CPU 字符串逻辑，拆开后调试切块边界可以零联网、零 token 成本毫秒级反复运行，避免每次改一行切片代码都白发两次在线 Embedding API 请求。
