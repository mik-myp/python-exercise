from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, Response, status

from app.deps import get_current_user, get_store
from app.schemas import (
    EntryCreate,
    EntryPublic,
    EntryUpdate,
    NoQuery,
    UserStored,
    to_public_entry,
)
from app.store import MemoryStore

router = APIRouter(prefix="/api/v1/entries", tags=["entries"])


@router.post(
    "",
    response_model=EntryPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_entry(
    current_user: Annotated[UserStored, Depends(get_current_user)],
    entry_input: Annotated[EntryCreate, Body()],
    _query: Annotated[NoQuery, Query()],
    store: Annotated[MemoryStore, Depends(get_store)],
) -> EntryPublic:
    """向当前用户的书架添加记录；同用户下书名与作者重复返回 409。"""
    if store.has_duplicate_book(current_user.id, entry_input.title, entry_input.author):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该书已在书架中",
        )
    stored = store.create_entry(
        user_id=current_user.id,
        title=entry_input.title,
        author=entry_input.author,
        status=entry_input.status,
    )
    return to_public_entry(stored)


@router.get(
    "",
    response_model=list[EntryPublic],
    status_code=status.HTTP_200_OK,
)
def list_entries(
    current_user: Annotated[UserStored, Depends(get_current_user)],
    _query: Annotated[NoQuery, Query()],
    store: Annotated[MemoryStore, Depends(get_store)],
) -> list[EntryPublic]:
    """按 entry_id 升序返回当前用户的全部书架记录。"""
    return [to_public_entry(item) for item in store.list_entries(current_user.id)]


@router.get(
    "/{entry_id}",
    response_model=EntryPublic,
    status_code=status.HTTP_200_OK,
)
def get_entry(
    current_user: Annotated[UserStored, Depends(get_current_user)],
    entry_id: Annotated[str, Path()],
    _query: Annotated[NoQuery, Query()],
    store: Annotated[MemoryStore, Depends(get_store)],
) -> EntryPublic:
    """读取当前用户的单条书架记录；非本人或不存在统一返回 404。"""
    entry = store.get_entry(current_user.id, entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )
    return to_public_entry(entry)


@router.patch(
    "/{entry_id}",
    response_model=EntryPublic,
    status_code=status.HTTP_200_OK,
)
def update_entry(
    current_user: Annotated[UserStored, Depends(get_current_user)],
    entry_id: Annotated[str, Path()],
    entry_updates: Annotated[EntryUpdate, Body()],
    _query: Annotated[NoQuery, Query()],
    store: Annotated[MemoryStore, Depends(get_store)],
) -> EntryPublic:
    """部分更新当前用户的书架记录；查重排除自身，通过后才写回。"""
    existing = store.get_entry(current_user.id, entry_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    changes = entry_updates.model_dump(exclude_unset=True)
    candidate = existing.model_copy(update=changes)

    if store.has_duplicate_book(
        current_user.id,
        candidate.title,
        candidate.author,
        exclude_entry_id=entry_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该书已在书架中",
        )

    store.save_entry(candidate)
    return to_public_entry(candidate)


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_entry(
    current_user: Annotated[UserStored, Depends(get_current_user)],
    entry_id: Annotated[str, Path()],
    _query: Annotated[NoQuery, Query()],
    store: Annotated[MemoryStore, Depends(get_store)],
) -> Response:
    """删除当前用户的书架记录；成功返回 204 无正文。"""
    if not store.delete_entry(current_user.id, entry_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
