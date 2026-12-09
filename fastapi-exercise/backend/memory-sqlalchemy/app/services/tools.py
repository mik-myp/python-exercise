"""面向聊天助手的强隔离只读工具集合与统一执行器（user_id 仅由服务端注入）。"""

import json

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Book, BookshelfEntry, ReadingNote


def list_my_books(
    db: Session,
    user_id: str,
    status: str | None = None,
    q: str | None = None,
    limit: int = 10,
) -> dict:
    """查询当前用户的书架列表，支持状态筛选、字面关键词匹配与条数上限控制。"""
    # 1. 校验模型传入的不可信参数（模型可能传错类型或越界值），非法时返回错误字典回传给模型自纠，绝不抛 500 炸掉整次请求
    if status is not None and status not in ("want", "reading", "finished"):
        return {"error": "status 只能是 want、reading、finished 之一"}

    if q is not None:
        if not isinstance(q, str):
            return {"error": "q 必须是 None 或者 str"}
        q = q.strip()

    # Python 中 bool 是 int 的子类（isinstance(True, int) == True），必须先显式排除 bool
    if isinstance(limit, bool) or not isinstance(limit, int):
        return {
            "error": f"limit 必须是整数（不能是 bool），收到：{type(limit).__name__}"
        }

    if not (1 <= limit <= 20):
        return {"error": f"limit 必须在 {1}~{20} 之间，收到：{limit}"}

    # 2. 强制按服务端注入的 user_id 过滤，再按需拼装状态与字面搜索条件
    base_stmt = (
        select(BookshelfEntry, Book)
        .join(Book, BookshelfEntry.book_id == Book.id)
        .where(BookshelfEntry.user_id == user_id)
    )

    if status is not None:
        base_stmt = base_stmt.where(BookshelfEntry.status == status)

    if q:
        base_stmt = base_stmt.where(
            or_(
                Book.title.contains(q, autoescape=True),
                Book.author.contains(q, autoescape=True),
            )
        )

    rows = db.execute(
        base_stmt.order_by(
            BookshelfEntry.updated_at.desc(), BookshelfEntry.id.asc()
        ).limit(limit)
    ).all()

    # 3. 序列化日期字段为 ISO 字符串，确保结果可直接 json.dumps
    items = [
        {
            "entry_id": entry.id,
            "title": book.title,
            "author": book.author,
            "status": entry.status,
            "rating": entry.rating,
            "started_at": entry.started_at.isoformat() if entry.started_at else None,
            "finished_at": entry.finished_at.isoformat() if entry.finished_at else None,
        }
        for entry, book in rows
    ]

    return {"items": items, "count": len(items)}


def get_my_reading_stats(db: Session, user_id: str) -> dict:
    """精确汇总当前用户的书架总数、各状态分布、已评分平均分与笔记总数。"""
    # 1. 初始化各状态计数与评分统计变量
    status_counts = {"want": 0, "reading": 0, "finished": 0}

    rated_count = 0  # 有评分的数量

    rated_total = 0  # 评分总数

    # 2. 仅查询当前用户的书架记录与笔记，并在代码里完成确定性统计
    books = db.scalars(
        select(BookshelfEntry).where(BookshelfEntry.user_id == user_id)
    ).all()

    notes = db.scalars(select(ReadingNote).where(ReadingNote.user_id == user_id)).all()

    for book in books:
        if book.rating is not None:
            rated_count += 1
            rated_total += book.rating

        if book.status in ("want", "reading", "finished"):
            status_counts[book.status] += 1

    return {
        "total": len(books),
        "status_counts": status_counts,
        "rated_count": rated_count,
        "avg_rating": round(rated_total / rated_count, 2) if rated_count > 0 else None,
        "total_notes": len(notes),
    }


def search_my_notes(
    db: Session, user_id: str, q: str | None = None, limit: int = 5
) -> dict:
    """按字面关键词搜索当前用户的读书笔记，并截断正文摘要控制上下文体积。"""
    # 1. 校验搜索词与条数范围（排除 bool 混入 int 检查）
    if q is not None:
        if not isinstance(q, str):
            return {"error": "q 必须是 None 或者 str"}
        q = q.strip()

    if isinstance(limit, bool) or not isinstance(limit, int):
        return {
            "error": f"limit 必须是整数（不能是 bool），收到：{type(limit).__name__}"
        }

    if not (1 <= limit <= 20):
        return {"error": f"limit 必须在 {1}~{20} 之间，收到：{limit}"}

    # 2. 锁定当前用户归属，在标题与正文中执行安全字面包含匹配
    base_stmt = select(ReadingNote).where(ReadingNote.user_id == user_id)

    if q:
        base_stmt = base_stmt.where(
            or_(
                ReadingNote.title.contains(q, autoescape=True),
                ReadingNote.content.contains(q, autoescape=True),
            )
        )

    rows = db.scalars(
        base_stmt.order_by(ReadingNote.updated_at.desc(), ReadingNote.id.asc()).limit(
            limit
        )
    ).all()

    # 3. 截断超过 300 字的正文并拼省略号，避免单篇长笔记撑爆上下文窗口
    items = [
        {
            "note_id": item.id,
            "title": item.title,
            "entry_id": item.entry_id,
            "excerpt": item.content[:300] + ("..." if len(item.content) > 300 else ""),
        }
        for item in rows
    ]

    return {"items": items, "count": len(items)}


CHAT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_my_books",
            "description": "查询当前用户的书架列表，支持筛选和搜索",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["want", "reading", "finished"],
                        "description": "可选，按阅读状态筛选",
                    },
                    "q": {
                        "type": "string",
                        "description": "可选，关键词搜索",
                    },
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 20,
                        "description": "可选，限制返回条，默认 10",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_my_reading_stats",
            "description": "汇总当前用户的阅读数据",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_my_notes",
            "description": "在当前用户的读书笔记中做关键词搜索",
            "parameters": {
                "type": "object",
                "properties": {
                    "q": {
                        "type": "string",
                        "description": "可选，关键词搜索",
                    },
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 20,
                        "description": "可选，限制返回条，默认 5",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
]


TOOL_REGISTRY = {
    "list_my_books": list_my_books,
    "get_my_reading_stats": get_my_reading_stats,
    "search_my_notes": search_my_notes,
}


def execute_user_tool(db: Session, user_id: str, name: str, raw_arguments: str) -> str:
    """按白名单分发只读工具并强绑定当前用户，将非法参数或越权注入转为错误 JSON 回传。"""
    # 1. 白名单过滤，拒绝未注册工具
    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"未知工具: {name}"}, ensure_ascii=False)

    # 2. 解析模型参数并通过「位置参数」强注入 db 与 user_id（而不是关键词参数）：
    #    如果模型被提示注入诱导，在 arguments JSON 里强塞 {"user_id": "别人ID"}，
    #    Python 在解包 **json_raw_arguments 时会直接报 TypeError("got multiple values for argument 'user_id'")，
    #    被下方 except TypeError 拦截转成错误 JSON 回传，彻底杜绝跨用户越权！
    try:
        json_raw_arguments = json.loads(raw_arguments) if raw_arguments.strip() else {}
        if not isinstance(json_raw_arguments, dict):
            return json.dumps({"error": "参数解析后不是 dict"}, ensure_ascii=False)
        try:
            result = TOOL_REGISTRY[name](db, user_id, **json_raw_arguments)
            return json.dumps(result, ensure_ascii=False)
        except TypeError as exc:
            return json.dumps(
                {"error": f"函数调用失败，{type(exc).__name__}: {exc}"},
                ensure_ascii=False,
            )
    except json.JSONDecodeError:
        return json.dumps({"error": "参数解析失败"}, ensure_ascii=False)
