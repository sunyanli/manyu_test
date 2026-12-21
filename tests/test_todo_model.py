from datetime import datetime, timezone

from src.models.todo import Todo


def test_todo_persists_with_name_and_description(db_session):
    todo = Todo(name="写周报", description="汇总本周进展", created_at=datetime.now(timezone.utc))
    db_session.add(todo)
    db_session.commit()
    db_session.refresh(todo)

    assert todo.id == 1
    assert todo.name == "写周报"
    assert todo.description == "汇总本周进展"
    assert todo.created_at is not None


def test_todo_description_defaults_to_empty_string(db_session):
    todo = Todo(name="喝水", created_at=datetime.now(timezone.utc))
    db_session.add(todo)
    db_session.commit()
    db_session.refresh(todo)

    assert todo.description == ""


def test_todo_ids_autoincrement(db_session):
    first = Todo(name="第一条", created_at=datetime.now(timezone.utc))
    second = Todo(name="第二条", created_at=datetime.now(timezone.utc))
    db_session.add_all([first, second])
    db_session.commit()

    assert second.id == first.id + 1
