from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.todo import Todo


def create_todo(db: Session, name: str, description: str = "") -> Todo:
    """新增一条待办事项并持久化，返回持久化后的 Todo。"""
    todo = Todo(
        name=name,
        description=description,
        created_at=datetime.now(timezone.utc),
    )
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo
