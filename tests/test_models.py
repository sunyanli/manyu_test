"""todo_app/models.py 的单元测试。"""
import re

from todo_app.models import Todo, TodoCreate, utc_now_iso


def test_utc_now_iso_format():
    value = utc_now_iso()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value), value


def test_todo_create_defaults():
    payload = TodoCreate(name="买牛奶")
    assert payload.name == "买牛奶"
    assert payload.description == ""


def test_todo_create_missing_name_defaults_to_empty():
    payload = TodoCreate()
    assert payload.name == ""


def test_todo_roundtrip():
    todo = Todo(
        id=1,
        name="买牛奶",
        description="下班顺路",
        created_at="2026-12-14T05:30:00Z",
    )
    assert todo.model_dump() == {
        "id": 1,
        "name": "买牛奶",
        "description": "下班顺路",
        "created_at": "2026-12-14T05:30:00Z",
    }
