from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import LlmCallLog

DEFAULT_DAILY_LLM_CALL_LIMIT = 50  # 默认一天内调用模型的次数


class DailyQuotaExceededError(RuntimeError):
    pass


def check_daily_llm_quota(
    db: Session,
    user_id: str,
    daily_limit: int = DEFAULT_DAILY_LLM_CALL_LIMIT,
) -> int:
    """检查用户今日（UTC）LLM 调用次数是否达上限，超限抛 DailyQuotaExceededError，未超返回今日已用次数。"""
    # 当天 UTC 零点
    today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    # 按用户查询当日使用模型的次数
    today_llm_used = (
        db.scalar(
            select(func.count(LlmCallLog.id))
            .select_from(LlmCallLog)
            .where(LlmCallLog.user_id == user_id, LlmCallLog.created_at >= today_start)
        )
        or 0
    )
    # 大于等于 默认一天内调用模型的次数 抛出错误
    if today_llm_used >= daily_limit:
        raise DailyQuotaExceededError("今日 AI 调用次数已达上限")

    return today_llm_used
