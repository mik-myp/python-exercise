"""Markdown 文本规范化、结构感知分块与 Contextual Chunking 服务。"""

import re
from dataclasses import dataclass

# 匹配 1~6 级 Markdown 标题：行首 1~6 个 # 后必须至少跟一个空格（防止把 #标签 误判为标题）
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

# 匹配围栏代码块起止行：行首允许缩进，至少 3 个连续 ` 或 ~，后跟可选语言名或空白
FENCE_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")

DEFAULT_CHUNK_SIZE = 300  # 单块目标最大字符数

DEFAULT_CHUNK_OVERLAP = 60  # 回退滑动窗口时的重叠字符数

CHUNK_STRATEGY_V1 = "markdown_contextual_v1"  # v1 切块策略标识（纳入文档指纹，切换切块算法时自动失效重建）


def split_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """按固定长度与重叠窗口切分文本，返回非空文本块列表。"""

    # 检验参数，避免不合法参数
    # 如果 chunk_overlap >= chunk_size，就会出现 step <= 0，下面的循环会一直卡死
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "参数非法：要求 chunk_size > 0 且 0 <= chunk_overlap < chunk_size"
        )

    # 去掉首尾空白；纯空白文本直接早退返回空列表
    cleaned = text.strip()

    if not cleaned:
        return []

    # 窗口每次向右滑动的距离（例如块宽 4、重叠 1 -> 每次前进 3 格）
    step = chunk_size - chunk_overlap
    start_index = 0
    chunks: list[str] = []

    while start_index < len(cleaned):
        end_index = start_index + chunk_size

        chunk = cleaned[start_index:end_index].strip()

        if chunk:
            chunks.append(chunk)
        # 分块结束后，判断末尾下标是否超过总长度，超过就不再继续循环
        if end_index >= len(cleaned):
            break

        start_index += step

    return chunks


@dataclass(frozen=True)
class MarkdownSection:
    """按 Markdown 标题切分出的单个章节片段（纯数据，不含数据库状态）。"""

    heading_path: tuple[
        str, ...
    ]  # 从外到内的多级标题路径快照（不可变元组，类比 TS readonly string[]）
    content: str  # 该标题下的章节正文（已去掉首尾空白）


def normalize_markdown_text(
    text: str,  # 原始笔记或 Markdown 正文（可能混有 \r\n、行尾空格与连续多空行）
) -> str:
    """规范化 Markdown 文本：统一换行符、清理行尾空白、压缩多余空行并保留行首缩进。"""

    # 1. 统一换行符：先将 \r\n 替换为 \n，再将残留的 \r 替换为 \n（顺序不能反，否则 \r\n 会被拆成两个 \n）
    text = text.replace("\r\n", "\n")

    text = text.replace("\r", "\n")

    # 2. 清理行尾空白：按 \n 拆行，对每一行只调用 rstrip()，再用 '\n'.join(...) 拼回去
    # 注意绝不能用 strip()，否则会把 Python 代码块和嵌套列表的行首缩进一起删掉
    text = "\n".join([item.rstrip() for item in text.split("\n")])

    # 3. 压缩多余空行：用 re.sub(r"\n{3,}", "\n\n", ...) 把 3 个及以上连续换行压成 2 个（保留段落间 1 个空行，去掉白占字数的空行堆叠）
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 4. 整体调用 .strip() 去掉整篇文本最开头和最末尾的空白后返回
    result = text.strip()

    return result


def parse_markdown_sections(
    text: str,  # 原始或已规范化的 Markdown 笔记正文
) -> list[MarkdownSection]:
    """按 Markdown 标题层级解析章节，并为每个非空正文段保留完整多级标题路径。"""

    cleaned = normalize_markdown_text(text)

    if not cleaned:
        return []

    sections: list[MarkdownSection] = []

    # 标题栈：每项存 (层级 1~6, 标题文案)，类比前端面包屑数组，用来追踪“当前正处在哪个父子标题下”
    heading_stack: list[tuple[int, str]] = []

    # 当前章节暂存的正文行（必须原样保留空行 ""，否则后面按 \n\n 切自然段时段落边界会丢失）
    body_lines: list[str] = []

    # 代码块围栏状态：None 表示当前在普通正文；非 None（"`" 或 "~"）表示正在围栏代码块内，期间绝不触发标题匹配
    fence_char: str | None = None

    # 记录开启围栏的长度（如 3 或 4），闭合时必须同字符且长度 >= 开启长度，防止 4 反引号包裹 3 反引号时提前闭合
    fence_len = 0

    def flush_section() -> None:
        """把当前攒下的 body_lines 结算成一个 MarkdownSection，并无条件清空暂存行。"""
        if not body_lines:
            return
        body_line = "\n".join(body_lines).strip()
        if body_line:
            section = MarkdownSection(
                # 必须拷成不可变 tuple 快照（类比 JS [...stack]），否则后续 pop/append 标题栈会污染已产出章节
                heading_path=tuple(title for _, title in heading_stack),
                content=body_line,
            )
            sections.append(section)

        # 无论 body_line 是否为空都要清空（例如 # 与 ## 之间夹了空行，清空后才不会把旧空行带进下一节）
        body_lines.clear()

    for line in cleaned.split("\n"):
        # 如果命中
        # 代码块的开始：
        #   fence_match.group(0)：```python
        #   fence_match.group(1)：```
        #   fence_match.group(2)：python
        # 代码块的结束：
        #   fence_match.group(0)：```
        #   fence_match.group(1)：```
        #   fence_match.group(2)：''
        fence_match = FENCE_PATTERN.match(line)
        # 不在代码块中，但 fence_match 命中，记录字符和长度，并添加到 body_lines 中
        if fence_char is None and fence_match:
            marker = fence_match.group(1)
            fence_char = marker[0]
            fence_len = len(marker)
            body_lines.append(line)
            continue
        # 在代码块中，先添加到 body_lines 中，在验证是否要闭合了
        if fence_char is not None:
            body_lines.append(line)
            # 检查是否要闭合了：命中 fence_match & 字符相同 & 长度 >= 开始长度 & 没有结尾
            if (
                fence_match
                and fence_match.group(1)[0] == fence_char
                and len(fence_match.group(1)) >= fence_len
                and fence_match.group(2).strip() == ""
            ):
                fence_char = None
                fence_len = 0
            continue

        # 如果命中
        #  match.group(0)：# PostgreSQL 笔记 或者 ## 1. 事务
        #  match.group(1)：# 或者 ##
        #  match.group(2)：PostgreSQL 笔记 或者 1. 事务
        match = HEADING_PATTERN.match(line)

        # 命中标题
        if match:
            level = len(match.group(1))  # 统计 # 个数作为标题层级（1~6）

            title = match.group(2).strip()

            # 遇到新标题前，先结算“旧标题路径下”攒好的正文，顺序不能反（否则旧正文会认错新标题当爹）
            flush_section()

            # 弹出所有层级 >= 当前标题的旧标题，实现同级切换或回退到更浅层级
            # 例：栈为 [(1, "笔记"), (2, "1. 事务"), (3, "1.1 行锁")]，遇到 ## 2. 索引（level=2）时弹掉 3 和旧 2
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()

            heading_stack.append((level, title))

        else:
            # 普通正文行与空行都原样保留，头尾多余空行由 flush_section 的 strip() 统一收口
            body_lines.append(line)

    # 循环结束别漏掉最后一段：文件末尾没有新标题触发结算，必须手动收尾一次
    flush_section()

    return sections


def split_section_content(
    content: str,  # 单个 Markdown 章节的正文（已由 parse_markdown_sections 切出）
    chunk_size: int = DEFAULT_CHUNK_SIZE,  # 单块目标最大字符数（默认 300）
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,  # 超长单段回退滑动窗口时的重叠字符数（默认 60）
) -> list[str]:
    """切分单个章节正文：整节不超长原样保留；超长按自然段聚合；单段超长回退滑动窗口。"""
    # 检验参数，避免不合法参数
    # 如果 chunk_overlap >= chunk_size，就会出现 step <= 0，下面的循环会一直卡死
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "参数非法：要求 chunk_size > 0 且 0 <= chunk_overlap < chunk_size"
        )

    cleaned = normalize_markdown_text(text=content)

    if not cleaned:
        return []

    # 三种情况

    # 情况1：整节不超长 → 整块保留，一刀不切
    #   输入："第一段。\n\n第二段。"（长 10 <= 20）
    #   输出：["第一段。\n\n第二段。"]

    if len(cleaned) <= chunk_size:
        return [cleaned]

    # 按空行拆出自然段（前面的 normalize_markdown_text 已保证段间空行不会超过 \n\n）
    paragraphs = [p.strip() for p in cleaned.split("\n\n") if p.strip()]

    chunks: list[str] = []

    # 暂存“正在贪心拼接的当前块”；空字符串表示当前还没有待结算的段落
    pre_para = ""

    for para in paragraphs:
        # 情况2：整节超长，但每段都不超长 → 按 \n\n 拼自然段
        #   输入："第一段有八个字。\n\n第二段有八个字。\n\n第三段有八个字。"（总长 28 > 20，每段 8 字）
        #   推演：第 1 段 + \n\n + 第 2 段 = 18 字 <= 20（拼成一块）；再拼第 3 段变 28 字 > 20（拼不下 → 先结算前两段，第 3 段新开一块）
        #   输出：["第一段有八个字。\n\n第二段有八个字。", "第三段有八个字。"]
        if len(para) <= chunk_size:
            if pre_para:
                # 试拼时显式带上 "\n\n"（2 个字符），避免漏算连接符导致实际块长悄悄超标
                candidate = f"{pre_para}\n\n{para}"
                if len(candidate) <= chunk_size:
                    pre_para = candidate
                else:
                    # 拼不下时只结算旧块，把当前 para 留在 pre_para 继续尝试与下一段合并
                    chunks.append(pre_para)
                    pre_para = para
            else:
                pre_para = para
        else:
            # 情况3：单个自然段自己就超长 → 先结算旧块，再回退滑动窗口
            # 输入："短段。\n\n" + "一二三四五六七八九十一二三四五六七八九十一二三四五"（第 2 段 25 字 > 20）
            # 输出：["短段。", "一二三四五六七八九十一二三四五六七八九十", "六七八九十一二三四五"]
            if pre_para:
                chunks.append(pre_para)
                pre_para = ""
            # 注意这两行必须在 if pre_para 外面：哪怕整节只有 1 个超长段（pre_para 初始为空），也必须切分入队
            split_text_chunks = split_text(
                para, chunk_size=chunk_size, chunk_overlap=chunk_overlap
            )
            chunks.extend(split_text_chunks)

    # 循环结束收尾：把最后留在缓冲区里的段落结算进 chunks，否则末段会静默丢失
    if pre_para:
        chunks.append(pre_para)

    return chunks


def build_contextual_chunks(
    title: str,  # 文档/笔记标题（拼在每个切片头部，消除孤立切片的归属缺失）
    content: str,  # 原始 Markdown 或纯文本正文
    chunk_size: int = DEFAULT_CHUNK_SIZE,  # 单块正文目标最大字符数（默认 300）
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,  # 超长单段回退滑动窗口时的重叠字符数（默认 60）
) -> list[str]:
    """按 Markdown 结构分块并为每块拼接文档标题与章节路径上下文前缀。"""
    # 检验参数，避免不合法参数
    # 如果 chunk_overlap >= chunk_size，就会出现 step <= 0，下面的循环会一直卡死
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "参数非法：要求 chunk_size > 0 且 0 <= chunk_overlap < chunk_size"
        )

    chunks = []

    normalized = normalize_markdown_text(text=content)

    if not normalized:
        return []

    sections = parse_markdown_sections(text=content)

    # 极端边界：整篇笔记只有标题行、没有正文（如 content = "# 待补充"）
    #    parse_markdown_sections("# 待补充") 会返回 []，但笔记本身并不是空白
    #    兜底：如果 sections 为空但 normalize_markdown_text(content) 非空，就退化为 [MarkdownSection(heading_path=(), content=normalized)]，正常拼出 "文档：...\n内容：# 待补充"
    if not sections:
        sections = [
            MarkdownSection(heading_path=(), content=normalized)
        ]  # 无章节，有内容

    cleaned_title = title.strip()

    for section in sections:
        # 将清洗后的 markdown 内容进行切分，得到 markdown 内容切块列表
        pieces = split_section_content(
            content=section.content,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        # 多级标题用 " > " 拼成面包屑（例如 "PostgreSQL 笔记 > 1. 事务 > 1.1 行锁"）；纯文本无标题时为空字符串
        chapter_str = " > ".join(list(section.heading_path))

        for piece in pieces:
            # 按行线性拼装：天然覆盖 (有/无文档标题 × 有/无章节路径) 全部 4 种组合，避免写多层 if/elif 漏分支
            parts: list[str] = []

            if cleaned_title:
                parts.append(f"文档：{cleaned_title}")

            if chapter_str:
                parts.append(f"章节：{chapter_str}")

            parts.append(f"内容：{piece}")

            chunks.append("\n".join(parts))

    return chunks
