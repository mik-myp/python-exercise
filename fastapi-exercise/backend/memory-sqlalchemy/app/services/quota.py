import os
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
    daily_limit: int | None = None,
) -> int:
    """检查用户今日（UTC）LLM 调用次数是否达上限，超限抛 DailyQuotaExceededError，未超返回今日已用次数。"""

    # 用于评测脚本放大当日模型限额，不传递 daily_limit 参数则取环境变量值，并增加保底 50，避免没有值
    if daily_limit is None:
        try:
            daily_limit = int(
                os.getenv("DAILY_LLM_CALL_LIMIT", "").strip()
                or DEFAULT_DAILY_LLM_CALL_LIMIT
            )
        except (TypeError, ValueError):
            raise ValueError("daily_limit 必须是数字")

    # 进一步处理 <= 0
    if (
        isinstance(daily_limit, bool)
        or not isinstance(daily_limit, int)
        or daily_limit <= 0
    ):
        raise ValueError("daily_limit 必须是大于 0 的有限数字")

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
