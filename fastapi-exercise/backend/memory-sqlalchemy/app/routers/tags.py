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
    # 1. 归属 user_id 必须取自服务端验签后的 current_user.id，绝不信任客户端传参
    tag = Tag(user_id=current_user.id, name=data.name)

    # 2. 直接写入并依靠数据库复合唯一约束 UNIQUE(user_id, name) 兜底：
    #    不同用户可以有同名标签，但同一用户重名会触发 PostgreSQL 23505 唯一冲突，必须先 db.rollback() 再转 409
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

    # 3. 返回 ORM 实例，交由 TagPublic（from_attributes=True + validation_alias="id"）映射为 tag_id 并隐藏 user_id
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
    # 1. 查询条件必须同时带 Tag.id 和 Tag.user_id：
    #    别人的标签和不存在的标签统一返回 404，绝不先查 id 再返 403（返 403 等于告诉攻击者“这个 ID 确实存在”）
    existing_tag = db.scalar(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )

    if not existing_tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标签不存在",
        )

    # 2. 改回原名属于幂等无变化操作，直接返回即可，避免无意义的 UPDATE 写库
    if existing_tag.name == data.name:
        return existing_tag

    # 3. 修改 ORM 属性会被 SQLAlchemy 脏检查自动追踪，commit 时发出 UPDATE；若改成自己另一个已有标签名则 23505 回滚转 409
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
