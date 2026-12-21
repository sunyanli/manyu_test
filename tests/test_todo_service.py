from sqlalchemy import select

from src.models.todo import Todo
from src.services.todo_service import create_todo


def test_create_todo_returns_persisted_todo(db_session):
    todo = create_todo(db=db_session, name="买牛奶", description="周末采购")

    assert todo.id is not None
    assert todo.name == "买牛奶"
    assert todo.description == "周末采购"
    assert todo.created_at is not None


def test_create_todo_without_description_uses_empty_string(db_session):
    todo = create_todo(db=db_session, name="倒垃圾")

    assert todo.description == ""


def test_create_todo_commits_to_database(db_session):
    created = create_todo(db=db_session, name="锻炼", description="每天30分钟")

    stored = db_session.scalar(select(Todo).where(Todo.id == created.id))
    assert stored is not None
    assert stored.name == "锻炼"
    assert stored.description == "每天30分钟"
