def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """按固定长度与重叠窗口切分文本，返回非空文本块列表。"""
    # 1. 参数防死循环守卫（放在最前面，哪怕传入空文本也要拦住非法配置）：
    #    如果 chunk_overlap >= chunk_size，步长 step <= 0，下面 while 循环会原地踏步卡死
    #    注意：抛异常用 raise，不能写成 return ValueError(...)（那样只会把异常对象当普通值返回）
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "参数非法：要求 chunk_size > 0 且 0 <= chunk_overlap < chunk_size"
        )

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
    note = (
        "在读《深度工作》时我记下：关闭所有手机通知，每天留出 90 分钟不受打扰的时间。"
    )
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
