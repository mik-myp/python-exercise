"""内存仓库：只负责存取，不处理 HTTP，也不处理密码和 JWT。"""

from dataclasses import dataclass, field

from app.models import BookStored, UserStored


@dataclass
class MemoryStore:
    """一次进程运行期间有效的数据仓库。

    users 的键是用户 ID 字符串，不是用户名。
    books 的第一层键是用户 ID 字符串，第二层键是书本 ID 字符串。
    """

    users: dict[str, UserStored] = field(default_factory=dict)
    books: dict[str, dict[str, BookStored]] = field(default_factory=dict)


memory_store = MemoryStore()


def get_memory_store() -> MemoryStore:
    """FastAPI 依赖：所有路由拿到的是同一个内存仓库实例。"""

    return memory_store
