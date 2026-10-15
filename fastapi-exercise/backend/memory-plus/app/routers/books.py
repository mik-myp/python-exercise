"""按当前用户隔离的书本 CRUD 接口。"""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Body, HTTPException, status

from app.dependencies import CurrentUser, StoreDep
from app.models import (
    BookCreate,
    BookPublic,
    BookStored,
    BookUpdate,
)
from app.storage import MemoryStore

router = APIRouter(prefix="/books", tags=["个人书单"])


def find_owned_book(
    store: MemoryStore,
    owner_id: str,
    book_id: str,
) -> BookStored | None:
    """当前用户 ID str + 书本 ID str -> 该用户自己的 BookStored | None。

    先进入当前用户的内层字典，天然不会看到其他用户的书本；
    因此“不存在”和“属于别人”对外都表现为同一种 404。
    """

    return store.books.get(owner_id, {}).get(book_id)


def get_owned_book_or_404(
    store: MemoryStore,
    owner_id: str,
    book_id: str,
) -> BookStored:
    """普通辅助函数，不是路由；查询、修改、删除共用归属规则。"""

    stored_book = find_owned_book(store, owner_id, book_id)
    if stored_book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="图书不存在",
        )
    return stored_book


def has_same_title_and_author(
    stored_book: BookStored,
    title: str,
    author: str,
) -> bool:
    """完整书名和完整作者都相等才算重复。"""

    return stored_book.title == title and stored_book.author == author


def to_public_book(stored_book: BookStored) -> BookPublic:
    """BookStored -> BookPublic：主动去掉 owner_id 这个内部字段。"""

    return BookPublic(
        id=stored_book.id,
        title=stored_book.title,
        author=stored_book.author,
        status=stored_book.status,
    )


@router.get(
    "",
    response_model=list[BookPublic],
    summary="获取当前用户书单",
)
async def list_books(current_user: CurrentUser, store: StoreDep) -> list[BookPublic]:
    """当前用户 ID str -> 内层字典 values -> 列表 -> 按 ID 字符串升序。"""

    user_books = store.books.get(current_user.id, {})
    sorted_books = sorted(user_books.values(), key=lambda book: book.id)
    return [to_public_book(book) for book in sorted_books]


@router.post(
    "",
    response_model=BookPublic,
    status_code=status.HTTP_201_CREATED,
    summary="创建书本",
)
async def create_book(
    payload: Annotated[BookCreate, Body()],
    current_user: CurrentUser,
    store: StoreDep,
) -> BookPublic:
    """BookCreate + 当前用户 -> BookStored -> BookPublic。

    ID 由 uuid4() 的 UUID 对象转换成字符串；
    owner_id 来自认证依赖，不来自请求体。
    """

    user_books = store.books.get(current_user.id, {})
    is_duplicate = any(
        has_same_title_and_author(book, payload.title, payload.author)
        for book in user_books.values()
    )
    if is_duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="这本书已在书单中",
        )

    book_id = str(uuid4())
    stored_book = BookStored(
        id=book_id,
        title=payload.title,
        author=payload.author,
        status=payload.status,
        owner_id=current_user.id,
    )

    # 查重和构造都成功后才创建当前用户的内层字典。
    user_books = store.books.setdefault(current_user.id, {})
    user_books[book_id] = stored_book

    return to_public_book(stored_book)


@router.get(
    "/{book_id}",
    response_model=BookPublic,
    summary="获取单本书",
)
async def read_book(
    book_id: str,
    current_user: CurrentUser,
    store: StoreDep,
) -> BookPublic:
    """路径 book_id str + 当前用户 -> BookStored -> BookPublic。"""

    stored_book = get_owned_book_or_404(store, current_user.id, book_id)
    return to_public_book(stored_book)


@router.patch(
    "/{book_id}",
    response_model=BookPublic,
    summary="部分更新书本",
)
async def update_book(
    book_id: str,
    payload: Annotated[BookUpdate, Body()],
    current_user: CurrentUser,
    store: StoreDep,
) -> BookPublic:
    """PATCH 的类型流：BookUpdate -> dict -> 合并后的 dict -> 新 BookStored。

    先生成候选记录并完成校验、查重，最后才写回内层字典；
    任何失败都不会破坏原记录。
    """

    stored_book = get_owned_book_or_404(store, current_user.id, book_id)

    # exclude_unset 能区分“没有提交”和“提交了 null”。
    update_data = payload.model_dump(exclude_unset=True)
    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="更新字段不能为 null",
        )

    if not update_data:
        return to_public_book(stored_book)

    candidate_data = stored_book.model_dump()
    candidate_data.update(update_data)
    candidate_book = BookStored.model_validate(candidate_data)

    is_duplicate = any(
        other.id != book_id
        and has_same_title_and_author(other, candidate_book.title, candidate_book.author)
        for other in store.books.get(current_user.id, {}).values()
    )
    if is_duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="这本书已在书单中",
        )

    store.books[current_user.id][book_id] = candidate_book
    return to_public_book(candidate_book)


@router.delete(
    "/{book_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除书本",
)
async def delete_book(
    book_id: str,
    current_user: CurrentUser,
    store: StoreDep,
) -> None:
    """成功返回 204 空响应；函数返回 None，而不是布尔值。"""

    get_owned_book_or_404(store, current_user.id, book_id)
    del store.books[current_user.id][book_id]
