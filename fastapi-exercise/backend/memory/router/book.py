from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from model.book import BookCreate, BookPublic, BookStore, BookUpdate
from model.user import UserPublic

from router.user import get_current_user

router = APIRouter(prefix="/books", tags=["books"])

books_dict: dict[str, dict[str, BookStore]] = {}


async def exist_book(user_books: list[BookStore], book: BookCreate):
    """判断是否书本是否重复，标题与作者唯一"""
    if not len(user_books):
        return False
    return len(
        list(
            filter(
                lambda b: (b.title == book.title) and (b.author == book.author),
                user_books,
            )
        )
    )


@router.get("/", response_model=list[BookPublic])
async def get_books(current_user: Annotated[UserPublic, Depends(get_current_user)]):
    """获取全部书本信息"""
    return sorted((books_dict.get(current_user.id, {})).values(), key=lambda b: b.id)


@router.post("/", response_model=BookPublic, status_code=201)
async def create_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book: BookCreate
):
    """创建书本"""
    user_books = books_dict.setdefault(current_user.id, {})
    result = await exist_book(user_books.values(), book)
    if result:
        raise HTTPException(status_code=409, detail="这本书已在书单中")
    book_id = str(uuid4())
    book_store = BookStore(
        id=book_id,
        title=book.title,
        author=book.author,
        status=book.status,
        owner_id=current_user.id,
    )
    books_dict[current_user.id][book_id] = book_store
    return BookPublic(
        id=book_id, title=book.title, author=book.author, status=book.status
    )


@router.get("/{book_id}", response_model=BookPublic)
async def get_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book_id: str
):
    """获取某个书本信息"""
    user_books = books_dict.get(current_user.id, {})
    book = user_books.get(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="图书不存在")
    return book


@router.patch("/{book_id}", response_model=BookPublic)
async def update_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)],
    book_id: str,
    book: BookUpdate,
):
    user_books = books_dict.get(current_user.id, {})
    store_book = user_books.get(book_id)

    # 检查查询结果，不是检查请求体 book。
    if store_book is None:
        raise HTTPException(status_code=404, detail="图书不存在")

    update_data = book.model_dump(exclude_unset=True)

    # 允许省略，但拒绝显式提交 null。
    if any(value is None for value in update_data.values()):
        raise HTTPException(status_code=422, detail="更新字段不能为 null")

    if not update_data:
        return store_book

    # 从完整记录生成新字典，保留 id、owner_id。
    candidate_data = store_book.model_dump()
    candidate_data.update(update_data)

    # 校验合并结果，得到完整的存储模型。
    update_item = BookStore.model_validate(candidate_data)

    # 检查最终的书名、作者组合，排除当前书本。
    for other in user_books.values():
        if (
            other.id != book_id
            and other.title == update_item.title
            and other.author == update_item.author
        ):
            raise HTTPException(
                status_code=409,
                detail="这本书已在书单中",
            )

    # 全部通过后才替换原记录，保存的仍然是模型。
    user_books[book_id] = update_item
    return update_item


@router.delete("/{book_id}", status_code=204)
async def delete_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book_id: str
):
    """删除某个书本"""
    user_books = books_dict.get(current_user.id, {})
    book = user_books.get(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="图书不存在")
    user_books.pop(book_id)
