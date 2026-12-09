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
