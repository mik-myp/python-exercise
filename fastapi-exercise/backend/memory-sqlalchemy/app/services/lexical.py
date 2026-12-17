"""中文全文检索词法服务：jieba 搜索引擎分词、复合编号保真与 PostgreSQL simple tsvector/tsquery 构造。"""

import re

import jieba

# 1. 复合编号/参数名正则（作用在全部转小写后的文本上）
#    例如：inc-2026-0814、innodb_lock_wait_timeout、err-k8s-137、v1.2、api/v2
#    为什么要单独捞？因为 PostgreSQL 默认碰到 "-" 会把 "-2026" 解析成负数，也会把参数名拆散
COMPOUND_CODE_PATTERN = re.compile(r"[a-z0-9]+(?:[-_./][a-z0-9]+)+")

# 2. 合法词元白名单：只允许纯数字、小写英文字母、中文汉字
#    好处是一石二鸟：既清掉标点空格，又天然挡住 PG to_tsquery 的语法符号（如 &, |, !, :, ', ()），防止用户输入把 SQL 查炸
VALID_TOKEN_PATTERN = re.compile(r"^[0-9a-z\u4e00-\u9fff]+$")

# 3. 停用词表（高频但毫无区分度的虚词）
#    原因：我们的查询是 OR 拼接，如果把 "的/是/在" 放进查询串，几乎每条切片都有 "的"，
#    会导致 GIN 倒排索引几乎命中心全表，既拖慢速度又把无关切片拉进候选池
SEARCH_STOPWORDS: frozenset[str] = frozenset(
    {
        "的",
        "了",
        "和",
        "是",
        "在",
        "有",
        "与",
        "及",
        "对",
        "中",
        "为",
        "什么",
        "哪些",
        "如何",
        "怎么",
        "吗",
        "呢",
        "啊",
        "the",
        "a",
        "an",
        "is",
        "are",
        "of",
        "to",
        "in",
        "for",
        "and",
        "or",
    }
)

# 单次全文查询最多拼接 32 个去重词元：防止用户粘贴一整段 500 字长文时拼出上百个 OR 拖垮 GIN 索引
MAX_QUERY_TOKENS = 32

# 全文分词策略版本号：纳入文档 SHA-256 指纹，将来修改停用词或分词规则时，旧笔记无需改正文也能自动重建 search_tsv
LEXICAL_STRATEGY_V1 = "jieba_simple_v1"


def tokenize_for_search(
    text: str,  # 原始笔记切片正文，或用户输入的原始问句
) -> list[str]:
    """将中英文文本切分为适用于 PostgreSQL simple tsvector 的安全词元列表（保留词频、保留复合编号）。"""

    # 1. 统一去掉首尾空白并转小写（让 "INC-2026-0814" 和 "inc-2026-0814" 命中同一个词元）；空串直接返回 []
    normalized_text = text.strip().lower()
    if not normalized_text:
        return []

    tokens: list[str] = []

    # 2. 先提取全部复合编号并“压扁”去分隔符（例如 "inc-2026-0814" -> "inc20260814"），放进列表最前面
    #    先将复合编号放在前面处理的原因是：防止在后续进行在线查库（build_or_tsquery）时，
    #    超过 MAX_QUERY_TOKENS（32 个去重词元）的长提问在进行截取把排在末尾的精确工单号给一刀砍掉了
    raw_compound_codes: list[str] = COMPOUND_CODE_PATTERN.findall(normalized_text)
    for raw_code in raw_compound_codes:
        compact_code = (
            raw_code.replace("-", "")
            .replace("_", "")
            .replace(".", "")
            .replace("/", "")
        )
        if compact_code and compact_code not in SEARCH_STOPWORDS:
            tokens.append(compact_code)

    # 3. 再用 jieba 搜索引擎模式切分整段正文（会把长词同时再拆细，提高召回率，如 "连接池" -> "连接"、"池"、"连接池"）
    #    只放行符合白名单（纯数字/小写英文/中文）且不在停用词表里的词元
    #    例："工单 INC-2026-0814 的故障" -> ["inc20260814", "工单", "inc", "2026", "0814", "故障"]
    for raw_token in jieba.cut_for_search(normalized_text):
        cleaned_token = raw_token.strip()
        if (
            VALID_TOKEN_PATTERN.fullmatch(cleaned_token)
            and cleaned_token not in SEARCH_STOPWORDS
        ):
            tokens.append(cleaned_token)

    return tokens


def build_tsvector_text(
    text: str,  # 待写入 document_chunks.search_tsv 的单条切片正文
) -> str:
    """将正文分词后以单空格拼接，供 PostgreSQL to_tsvector('simple', ...) 入库使用（保留词频）。"""
    # 刻意不去重！
    # 例如：切片里出现 3 次 "延迟" -> 拼出 "... 延迟 ... 延迟 ... 延迟"
    # PostgreSQL 存进 search_tsv 会记成 '延迟':3,7,12，查询时 ts_rank_cd 就能看出“这篇切片重点就在讲延迟”，给它更高分
    return " ".join(tokenize_for_search(text))


def build_or_tsquery(
    query: str,  # 用户在线提问的原始字符串
) -> str:
    """将用户问句转为 PostgreSQL to_tsquery('simple', ...) 可安全执行的 OR 查询串（保序去重 + 截断）。"""
    # 1. 用和入库完全同一套分词规则切词（保证“存进去的词”和“查出来的词”长得一模一样）
    tokens = tokenize_for_search(text=query)

    # 2. 保序去重（类似 JS 的 [...new Set(tokens)]，Python 3.7+ 字典天然按插入顺序保留 key）
    #    为什么查询必须去重？如果问句里出现两次 "延迟"，拼成 "延迟 | 延迟" 会导致 ts_rank_cd 给 "延迟" 重复算分
    unique_tokens = list(dict.fromkeys(tokens))

    # 3. 截断前 MAX_QUERY_TOKENS（32）个词并用 OR (" | ") 拼接
    #    - 为什么用 OR 而不是 AND？用户口语问句常带修饰词（如 "线上"、"请问"），AND 只要切片缺任意 1 个词就直接 0 命中；
    #      用 OR 只要命中任意词就先捞进来，命中越全的切片 ts_rank_cd 分数自然排越前面
    #    - 为什么不怕截断漏掉关键编号？因为第 2 步已经把复合编号排在最前面了
    return " | ".join(unique_tokens[:MAX_QUERY_TOKENS])
