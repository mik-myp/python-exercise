import math

from openai.types.chat import ChatCompletionMessageParam

DEFAULT_MAX_CONTEXT_TOKENS = 4000  # 默认最大上下文

DEFAULT_OUTPUT_RESERVE_TOKENS = 1000  # 默认模型输出的 max_tokens

DEFAULT_TOOL_RESERVE_TOKENS = 600  # 默认工具输出的 tokens


class ContextBudgetExceededError(ValueError):
    pass


def estimate_text_tokens(text: str) -> int:
    """保守估算一段文本占用的 token 数，空串返回 0。"""

    ascii_chars = [
        t for t in text if t.isascii()
    ]  # ASCII 字符（英文、数字、符号、空格）：按 1/3 token/字符 估算

    non_ascii_chars = [
        t for t in text if not t.isascii()
    ]  # 非 ASCII 字符（汉字、中文标点等）：按 1.5 tokens/字 估算

    return math.ceil(len(ascii_chars) * 1 / 3 + len(non_ascii_chars) * 1.5)


def estimate_message_tokens(message: dict) -> int:
    return (
        estimate_text_tokens(message.get("content") or "") + 4
    )  # 每条消息额外加 4 tokens


def build_chat_messages_with_budget(
    system_prompt: str,
    history_messages: list[ChatCompletionMessageParam],
    user_content: str,
    max_context_tokens: int = DEFAULT_MAX_CONTEXT_TOKENS,
    output_reserve_tokens: int = DEFAULT_OUTPUT_RESERVE_TOKENS,
    extra_reserve_tokens: int = 0,
) -> tuple[list[ChatCompletionMessageParam], int]:
    """按上下文预算倒序保留最新历史，返回 (最终消息列表, 被裁掉的历史条数)。"""

    # 1. 构建 system 和 user 消息
    system_msg = {"role": "system", "content": system_prompt}

    user_msg = {"role": "user", "content": user_content}

    # 2. 绝对不能裁的固定开销：模型最大输出 tokens + 额外预留的 tokens（比如工具等等）+ 系统提示词 tokens + 用户发送的最新消息 tokens + 请求末尾固定余量 2 tokens
    fixed_tokens = (
        output_reserve_tokens
        + extra_reserve_tokens
        + estimate_message_tokens(system_msg)
        + estimate_message_tokens(user_msg)
        + 2
    )
    # 3. 历史消息所能支配的 tokens：最大上下文 tokens - 绝对不能裁的固定开销
    history_budget = max_context_tokens - fixed_tokens

    # 4. 如果历史消息所能支配的 tokens 小于 0 了，说明超过了上下文预算
    if history_budget < 0:
        raise ContextBudgetExceededError("消息内容过长，超出上下文预算")

    # 5. 倒着遍历 history_messages，优先装最近的历史消息，装不进去就舍弃，装的同时更新历史消息所能支配的 tokens

    kept: list[ChatCompletionMessageParam] = []

    for msg in reversed(history_messages):
        cur_msg_tokens = estimate_message_tokens(msg)
        if cur_msg_tokens <= history_budget:
            kept.append(msg)
            history_budget -= cur_msg_tokens
        else:
            break

    # 6. 将倒序收集的 kept 进行翻转回正序
    kept.reverse()

    # 7. 额外的处理，防止出现孤儿的情况，导致语义上无头无尾
    #    例如：经过以上操作处理后的 kept: [('system', '你好'), ('assistant', '一答'), ('user', '二问'), ('assistant', '二答'), ('user', '继续')]
    #         "一问" 因为装不下被裁掉了，但它的回答 ('assistant', '一答') 却孤零零留在了 system 后面
    #         因此在 kept.reverse() 之后、最终 return 之前，加一个极简 while 循环：只要 kept 不为空，且 kept[0]["role"] != "user"，就把头部这条孤儿弹掉
    while kept and kept[0]["role"] != "user":
        # list.pop() 不传参数时（和 JS 的 arr.pop() 一样），弹的是数组最末尾，不是开头！
        # 传入下标 0，才等价于 JS 的 arr.shift()，从头部弹掉
        kept.pop(0)

    # 7. 拼接最终列表并返回：[system, *kept, user]
    return (
        [system_msg, *kept, user_msg],
        len(history_messages) - len(kept),
    )
