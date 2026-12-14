"""待办事项数据模型与时间工具。"""
from datetime import datetime, timezone

from pydantic import BaseModel


def utc_now_iso() -> str:
    """返回当前 UTC 时间的 ISO 8601 字符串（秒精度）。"""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class TodoCreate(BaseModel):
    """创建待办事项的请求体。name 缺失时默认为空串，由路由做非空校验。"""

    name: str = ""
    description: str = ""


class Todo(BaseModel):
    """已持久化的待办事项。"""

    id: int
    name: str
    description: str
    created_at: str
