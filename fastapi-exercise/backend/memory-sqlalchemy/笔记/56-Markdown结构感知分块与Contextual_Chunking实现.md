# Memory v2 · 56：Markdown 结构感知分块与 Contextual Chunking 实现

最近更新：2026-12-16

固定窗口切块（`v0`）只管数满 300 个字符就落刀，极易把完整的代码块拦腰切断，还会造出脱离标题归属的“孤儿切片”。

本篇沉淀 `v1` 的核心实现：[app/services/chunking.py](../app/services/chunking.py)（Markdown 规范化、围栏代码块状态机、三层正文切分与确定性上下文前缀）以及 [app/services/rag.py](../app/services/rag.py) 的策略指纹升级与增量接入。

---

## 1. 固定窗口切块的 2 个硬伤（极小假数据推演）

假设知识库里有两篇很像的技术笔记，用 `v0` 的固定窗口（为了方便手算，这里把窗口缩小到 `chunk_size=70, chunk_overlap=10`）去硬切：

**笔记 A（PostgreSQL 笔记）**：

````markdown
# PostgreSQL 事务隔离笔记
## Repeatable Read
在该模式下，并发修改同一行且前者已提交时，后者直接报 serialization_failure，必须重试。
```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
```
````

**笔记 B（MySQL 笔记）**：

```markdown
# MySQL InnoDB 事务隔离笔记
## Repeatable Read
在该模式下，读取走 MVCC 快照；更新同一行会触发当前读加锁，不会报 serialization_failure。
```

按固定字符数一刀切下去，这两篇笔记会立刻暴露 2 个致命硬伤：

### 硬伤一：语义与代码块拦腰截断（看笔记 A）

`v0` 数满 70 个字符就机械落刀，刚好砍在笔记 A 的 SQL 代码块正中间：

```text
[笔记 A · 块 1] # PostgreSQL 事务隔离笔记\n## Repeatable Read\n在该模式下，并发修改同一行且前者已提交时，后者直接报 seria
[笔记 A · 块 2] 接报 serialization_failure，必须重试。\n```sql\nBEGIN ISOLATION LEVEL REPEATAB
[笔记 A · 块 3] LEVEL REPEATABLE READ;\nUPDATE accounts SET balance = balance - 100 WHERE id = 1;\n```
```

结果 `块 1` 连错误名 `serialization_failure` 都被劈断，`块 2` 和 `块 3` 把一条完整的 SQL 事务代码块撕成两半——`块 3` 里既没有 `PostgreSQL` 也没有 `Repeatable Read`，检索时极易被挤出 Top-5。

### 硬伤二：指代与归属丢失（对比笔记 A 与笔记 B 的第 2 块）

再把笔记 B 也按固定窗口切开，把两篇笔记的第 2 块并排摆在一起：

```text
[笔记 A · 块 2] 接报 serialization_failure，必须重试。\n```sql\nBEGIN ISOLATION LEVEL REPEATAB
[笔记 B · 块 2] 在该模式下，读取走 MVCC 快照；更新同一行会触发当前读加锁，不会报 serialization_failure。
```

开头的 `# PostgreSQL 事务隔离笔记` 和 `# MySQL InnoDB 事务隔离笔记` 全都留在了各自的 `块 1` 里。`块 2` 变成向量后，彻底丢失了“我属于 PostgreSQL 还是 MySQL、属于哪个章节”的归属信息，遇到镜像干扰文档极易排错位。

### `v1` 的解法：结构切分 + 确定性上下文前缀

先按 Markdown 标题层级把笔记拆成完整章节（保护 ` ```sql ` 代码块不被误切），再按自然段边界处理超长章节，最后给每个切片戴上“身份证”：

````text
[笔记 A · v1 切片]
文档：PostgreSQL 事务隔离笔记
章节：PostgreSQL 事务隔离笔记 > Repeatable Read
内容：在该模式下，并发修改同一行且前者已提交时，后者直接报 serialization_failure，必须重试。
```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
```
````

```text
[笔记 B · v1 切片]
文档：MySQL InnoDB 事务隔离笔记
章节：MySQL InnoDB 事务隔离笔记 > Repeatable Read
内容：在该模式下，读取走 MVCC 快照；更新同一行会触发当前读加锁，不会报 serialization_failure。
```

前端视角类比：这就像把一整棵 DOM 树按 `<section>` 拆成组件，再给每个组件贴上面包屑路径（`Breadcrumb`），而不是按字符数把 HTML 字符串硬截断。

---

## 2. 四步流水线与核心机制

[app/services/chunking.py](../app/services/chunking.py) 采用单向依赖拆分（只做纯内存字符串变换，不依赖数据库或模型 SDK），整条管道分成 4 个职责单一的小函数：

```text
原始正文
  │
  ▼ 1. normalize_markdown_text：统一 \n、去行尾空格（保缩进）、压连续空行
  ▼ 2. parse_markdown_sections：标题栈 + 围栏代码块状态机 → list[MarkdownSection]
  ▼ 3. split_section_content：整节保留 → \n\n 自然段贪心聚合 → 超长单段回退滑动窗口
  ▼ 4. build_contextual_chunks：线性拼装 文档/章节/内容 前缀 + 纯标题兜底
最终切片列表 list[str]
```

### 为什么代码块状态机必须同时记录 `fence_char` 和 `fence_len`？

如果文档里用 4 个反引号（或波浪线 `~~~~`）包了一段 Markdown 教学示例，里面还嵌套着 3 个反引号的代码块：

````markdown
````markdown
```python
# 初始化数据库连接
```
````
````

如果只用单个布尔值 `in_code_block = not in_code_block`，扫到内层的 ```` ```python ```` 就会误判“代码块结束了”，下一行 `# 初始化数据库连接` 立刻被当成一级标题切碎整块代码。

遵循 CommonMark 规则，只有**字符种类相同**（同为 `` ` `` 或同为 `~`）、**闭合长度 `>=` 开启长度**、且**闭合行后面没有额外非空白字符**时，才算真正退出代码块。

### 为什么自然段聚合不加字符重叠，超长单段回退才加重叠？

| 切分场景 | 落刀位置 | 是否加字符重叠 | 原因 |
| :--- | :--- | :---: | :--- |
| 整节不超长 / 按 `\n\n` 拼自然段 | 完整段落边界 | **不加** | 没有把句子或关键词砍断；硬拼字符级 overlap 会制造残缺半句污染向量并白耗 Token |
| 单个自然段超过 `chunk_size` | 字符下标硬切 | **必须加** | 被迫在句子中间落刀，必须靠 `chunk_overlap` 缝合伤口，防止跨刀口的关键词丢失 |

### 为什么 `heading_path` 要存成不可变 `tuple` 快照？

解析过程中只有一个可变的 `heading_stack: list[tuple[int, str]]` 不断 `pop` 和 `append`。

每次结算章节时必须转成 `tuple(title for _, title in heading_stack)`（类比 JS 的 `[...stack]` 浅拷贝快照），否则所有章节共享同一份引用，后续弹栈会把前面已产出的章节路径全部改乱。

---

## 3. 核心源码：[app/services/chunking.py](../app/services/chunking.py)

本文件为本步新建模块，完整收纳从 `rag.py` 迁入的 `split_text`（单一真理源）与 Markdown 结构分块流水线：

```python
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
```

---

## 4. 策略指纹与入库接入：[app/services/rag.py](../app/services/rag.py)（本步增量改动）

为什么必须把 `chunk_strategy` 纳入内容指纹？

当系统从 `v0` 升级到 `v1` 时，老笔记的 `title`、`content`、`embedding_model`、`chunk_size`、`chunk_overlap` **全都没有变**。如果指纹不含 `chunk_strategy`，幂等检查会判定“内容未变化”而直接 `skipped`，老笔记永远停留在旧切块里。

以下是 [app/services/rag.py](../app/services/rag.py) 本步的增量改动：

```python
# ... 前序导入省略，详见 app/services/rag.py ...
from app.services.chunking import (
    CHUNK_STRATEGY_V1,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    build_contextual_chunks,
    split_text as split_text,  # 显式重导出（PEP 484 约定），保持旧代码与单测兼容且防格式化工具误删  # noqa: PLC0414
)

# ... IndexNoteResult / RetrievedChunk 省略 ...

def compute_document_checksum(
    title: str,
    content: str,
    embedding_model: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    chunk_strategy: str = CHUNK_STRATEGY_V1,  # 切块策略版本标识：升级切块算法时即使正文未改也会自动失效重建
) -> str:
    """计算文档内容与切块/向量配置的 SHA-256 指纹（固定 64 位十六进制）。"""
    # 把模型名与切块参数一并算进指纹：即使正文一字未改，换模型或调切块宽也会自动失效并触发重建
    arg_dict = {
        "title": title,
        "content": content,
        "embedding_model": embedding_model,
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "chunk_strategy": chunk_strategy,
    }

    # 用 JSON 序列化 + sort_keys=True（类比 JS JSON.stringify），防止 "笔记\n\n第一段"+"第二段" 与 "笔记"+"第一段\n\n第二段" 拼接碰撞
    arg_str = json.dumps(arg_dict, ensure_ascii=False, sort_keys=True)

    return hashlib.sha256(arg_str.encode("utf-8")).hexdigest()

# ... embed_texts 省略 ...

def index_reading_note(
    db: Session,
    note: ReadingNote,
    *,
    model: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> IndexNoteResult:
    # ... 解包 note_id / user_id / title / content ...

    # 计算新指纹（显式传入 CHUNK_STRATEGY_V1）
    new_checksum = compute_document_checksum(
        title=title,
        content=content,
        embedding_model=target_model,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        chunk_strategy=CHUNK_STRATEGY_V1,
    )

    # ... 首次入库分支与内容变更更新分支均替换为：
    chunks = build_contextual_chunks(
        title=title,
        content=content,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    # ... 版本号 +1、先入新切片、再删 version != next_active_version 旧切片 ...
```

---

## 5. 本步亲手踩过的 5 个实战真坑

### 真坑 1：`parse_markdown_sections` 过滤空行导致段落边界消失

**触发条件与现象**：在普通行分支顺手写了 `if line:`，把空行过滤掉后再用 `"\n".join(body_lines)` 拼回正文，导致原本的段落分隔 `"\n\n"` 全部变成单换行 `"\n"`。

```python
# ❌ 空行被吞掉，下游 split_section_content 按 "\n\n" 拆自然段彻底失效，整节被迫退回定长硬切
else:
    if line:
        body_lines.append(line)

# ✅ 普通正文行与空行原样保留，首尾多余空行交给 flush_section() 的 .strip() 统一收口
else:
    body_lines.append(line)
```

**底层根因**：段间空行在 Markdown 里是语义边界信号（分隔段落），不是垃圾噪声；只需在 `normalize_markdown_text` 把 3 个以上连续换行压成 `\n\n`，解析阶段必须原样放行。

### 真坑 2：`flush_section` 把 `body_lines.clear()` 缩进在 `if body_line:` 内部

**触发条件与现象**：遇到 `# 总标题` 与 `## 子标题` 之间只夹了空行的情况，`body_lines` 是 `[""]`，`.strip()` 后变成 `""`，如果 `clear()` 缩进在 `if body_line:` 里就不会执行，旧空行会残留带进下一节。

```python
# ❌ 空正文时不清空，残留空行会一路拖进后续章节
if body_line:
    sections.append(...)
    body_lines.clear()

# ✅ 退一层缩进，只要触发结算就无条件清空缓存
if body_line:
    sections.append(...)
body_lines.clear()
```

### 真坑 3：`split_section_content` 的 3 处边界失误（缩进吞段 + 破坏贪心 + 漏末段）

**触发条件与现象**：
1. 把超长单段的 `split_text(...)` 缩进写进 `if pre_para:` 内部——一旦整节**只有 1 个超长单段**（前面没有短段，`pre_para == ""`），直接跳过返回 `[]`，整节知识从索引里静默蒸发。
2. 拼不下时写 `chunks.extend([pre_para, para]); pre_para = ""`——把本可以和下一段合并的 `para` 提前踢出缓冲区，破坏贪心聚合。
3. 循环结束后忘了结算留在 `pre_para` 里的最后一个块，导致末段静默丢失。

```python
# ❌ 三连坑：单超长段蒸发 + 破坏贪心 + 丢末段
if len(para) <= chunk_size:
    if len(f"{pre_para}\n\n{para}") <= chunk_size:
        pre_para = f"{pre_para}\n\n{para}"
    else:
        chunks.extend([pre_para, para])
        pre_para = ""
else:
    if pre_para:
        chunks.append(pre_para)
        pre_para = ""
        chunks.extend(split_text(para, chunk_size=chunk_size, chunk_overlap=chunk_overlap))

# ✅ 正确结构：拆清缓冲结算与超长切分，循环后补一次收尾
if len(para) <= chunk_size:
    if pre_para:
        candidate = f"{pre_para}\n\n{para}"
        if len(candidate) <= chunk_size:
            pre_para = candidate
        else:
            chunks.append(pre_para)
            pre_para = para
    else:
        pre_para = para
else:
    if pre_para:
        chunks.append(pre_para)
        pre_para = ""
    chunks.extend(split_text(para, chunk_size=chunk_size, chunk_overlap=chunk_overlap))

if pre_para:
    chunks.append(pre_para)
```

### 真坑 4：`build_contextual_chunks` 用嵌套 `if/elif` 漏掉 4 选 1 组合

**触发条件与现象**：文档标题（有/无）× 章节路径（有/无）共有 4 种组合。用 `if chapter_str and cleaned_title / elif not chapter_str` 写分支时，漏掉了“无文档标题、但有 Markdown 章节”的组合，导致切片被静默丢弃。

```python
# ❌ 嵌套条件容易漏掉真值表分支
if chapter_str and cleaned_title:
    chunks.append(f"文档：{cleaned_title}\n章节：{chapter_str}\n内容：{piece}")
elif not chapter_str:
    ...

# ✅ 线性组装，天然覆盖全部 4 种组合
parts: list[str] = []
if cleaned_title:
    parts.append(f"文档：{cleaned_title}")
if chapter_str:
    parts.append(f"章节：{chapter_str}")
parts.append(f"内容：{piece}")
chunks.append("\n".join(parts))
```

### 真坑 5：`rag.py` 搬走 `split_text` 后被编辑器自动删掉未使用导入

**触发条件与现象**：把 `split_text` 迁去 `chunking.py` 后，`rag.py` 本身不再调用它，只在顶部写 `from app.services.chunking import split_text` 以便旧测试继续 `from app.services.rag import split_text`；保存文件时自动格式化/Linter 认为它是未使用导入直接删掉，导致 `AttributeError: module 'app.services.rag' has no attribute 'split_text'`。

```python
# ❌ 普通导入在本文件未引用时，容易被 Ruff / IDE 整理导入直接删掉
from app.services.chunking import split_text

# ✅ PEP 484 显式重导出（或放入 __all__），明确声明“供外部模块导入使用”
from app.services.chunking import split_text as split_text
```

---

## 6. 核心设计权衡

### 权衡一：确定性标题前缀 vs Anthropic LLM 离线摘要

真实生产中并不会无脑上 LLM 生成上下文摘要，而是按语料形态选型：

| 维度 | 确定性结构前缀（本项目 `v1`） | LLM 离线生成摘要（Anthropic 原论文方案） |
| :--- | :--- | :--- |
| 适用语料 | 带清晰 `# / ## / ###` 的技术文档、Wiki、个人笔记 | **没有标题目录的长文**：合同扫描件、PDF 财报、会议/客服逐字稿 |
| 额外成本与延迟 | **零额外 LLM Token，微秒级同步完成** | 每块都要喂整篇原文调一次 LLM，直连会拖垮写入接口 |
| 稳定性 | 100% 确定性，绝不漂移或编造 | 存在摘要幻觉与重跑波动风险 |

> **如果生产中真的要给无标题长文上 LLM 离线摘要，必须配套两个工程手段**：
>
> 1. **Prompt Caching（前缀缓存）**：假设一篇 5000 字合同切出 20 块，每块都把“5000 字全文”放在 Prompt 开头，只换末尾那 1 块内容。开启缓存后，厂商把前 5000 字的 KV Cache 缓存下来，后 19 次调用只需按缓存低价计费（通常打 1 折）且大幅省掉 Prefill 计算。
> 2. **异步 Worker 队列**：上传文档接口只负责把原文落库并返回 `202 Accepted`（“已受理，后台索引中”），把耗时的“LLM 逐块摘要 + Embedding 入库”扔给后台队列任务（如 Celery / ARQ / RQ）异步慢慢跑，绝不让 HTTP 请求干等几十秒超时。

### 权衡二：零改表合存 vs 拆分展示与向量字段

本项目 `v1` 选择零改表：直接把带 `文档：...\n章节：...\n内容：...` 前缀的文本存进 `DocumentChunk.content`，向量化与给 LLM 的证据共用同一份文本。

代价是前端卡片展示切片时会看到前缀文字；在成熟产品里通常会拆成 `raw_content`（给前端高亮）、`section_path`（做面包屑过滤）和 `embedding_text`（专供向量化），这项刻意简化已登记在 [DESIGN.md](../DESIGN.md) 中。

### 权衡三：跨段强代词怎么补救？

按自然段切分不加字符重叠，遇到极少数“第 2 段开头写‘上述方案缺点很大’”的跨段指代时，生产上有两种更干净的补救方式：

1. **句子级重叠**：只借前一段最后 1 句完整的话，绝不截半个词。
2. **小块检索 + 邻块/父块扩展（Window / Parent-Child Expansion）**：检索时用小块算精准向量，捞出 Top-K 后顺手把数据库里 `chunk_index - 1` 和 `chunk_index + 1`（或整个父章节）一起捞出来喂给 LLM。

---

## 7. 30 秒速查 Q&A

### Q1：为什么 `normalize_markdown_text` 只能每行调用 `rstrip()`，不能用 `strip()`？

因为 Python 代码块、YAML 配置和 Markdown 嵌套列表都依赖**行首缩进**表达语法层级；用 `strip()` 会把行首空格一起抹掉，直接破坏代码语法和列表结构。

### Q2：如果一篇笔记只有标题行（如 `# 待补充`），没有正文行，`build_contextual_chunks` 会怎么处理？

`parse_markdown_sections` 会返回空列表 `[]`。`build_contextual_chunks` 检测到 `sections` 为空但规范化后的 `normalized` 非空时，会兜底退化成单个无路径章节 `MarkdownSection(heading_path=(), content=normalized)`，避免误判成空笔记报错。

### Q3：升级到 `v1` 后，旧的 3 块笔记缩成 1 块，会不会残留旧的第 2、3 块“幽灵切片”？

不会。`index_reading_note` 会把 `Document.active_version` 自增为新版本，先写入全部新版本切片，再在同一个短写事务内执行 `DELETE FROM document_chunks WHERE document_id = :doc_id AND version != :next_version`，连根清掉所有旧版本切片。

### Q4：什么时候才需要上 LLM 离线生成上下文摘要？

只有文档本身**没有可靠标题结构**（如长合同、会议/访谈逐字稿、PDF 扫描文本）且预算允许接入 **Prompt Caching + 异步 Worker 队列** 时，才考虑用 LLM 离线摘要替代确定性标题前缀。
