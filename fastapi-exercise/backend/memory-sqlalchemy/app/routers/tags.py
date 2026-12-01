from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import Tag, User
from app.schemas import NoQuery, TagCreate, TagPublic, TagUpdate

router = APIRouter(prefix="/api/v2", tags=["tags"])


@router.post(
    "/tags",
    response_model=TagPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_tag(
    query: Annotated[NoQuery, Query()],
    data: Annotated[TagCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """为当前登录用户创建个人标签。"""
    # 1. 绑定当前登录用户归属，构造标签对象
    tag = Tag(user_id=current_user.id, name=data.name)

    # 2. 写入数据库；同用户重名触发唯一约束（23505）时先回滚再转 409
    db.add(tag)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="标签名称已存在",
            )
        else:
            raise

    # 3. 返回 ORM 实例，交由 TagPublic 映射 tag_id 并过滤 user_id
    return tag


@router.get(
    "/tags",
    response_model=list[TagPublic],
    status_code=status.HTTP_200_OK,
)
def get_tags(
    query: Annotated[NoQuery, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """按创建时间和 ID 升序返回当前用户的全部标签。"""
    # 只在数据库层查询当前用户的标签，用 (created_at, id) 保证排序确定
    return db.scalars(
        select(Tag)
        .where(Tag.user_id == current_user.id)
        .order_by(Tag.created_at.asc(), Tag.id.asc())
    ).all()


@router.patch(
    "/tags/{tag_id}",
    response_model=TagPublic,
    status_code=status.HTTP_200_OK,
)
def update_tag(
    query: Annotated[NoQuery, Query()],
    tag_id: Annotated[str, Path()],
    data: Annotated[TagUpdate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """重命名当前用户的指定标签，同名直接幂等返回，重名返回 409。"""
    # 1. 同时按 id 和 user_id 查询，避免暴露他人标签的存在
    existing_tag = db.scalar(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )

    if not existing_tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标签不存在",
        )

    # 2. 名称未变时直接返回，避免无意义写库
    if existing_tag.name == data.name:
        return existing_tag

    # 3. 更新名称并提交，唯一约束冲突时回滚转 409
    existing_tag.name = data.name

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="标签名称已存在",
            )
        else:
            raise

    return existing_tag


@router.delete(
    "/tags/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_tag(
    query: Annotated[NoQuery, Query()],
    tag_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """删除当前用户的指定标签，并由外键级联清理关联表记录。"""
    # 1. 校验标签存在且属于当前用户
    existing_tag = db.scalar(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )

    if not existing_tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标签不存在",
        )

    # 2. 删除标签并提交，entry_tags 中的关联行由数据库 CASCADE 自动清理
    db.delete(existing_tag)

    db.commit()
