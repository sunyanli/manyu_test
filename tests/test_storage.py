"""todo_app/storage.py 的单元测试。"""
import json

from todo_app.storage import JsonTodoStorage


def test_add_creates_file_and_assigns_id(tmp_path):
    storage = JsonTodoStorage(tmp_path / "todos.json")
    todo = storage.add("买牛奶", "下班顺路")
    assert todo.id == 1
    assert todo.name == "买牛奶"
    assert todo.description == "下班顺路"
    assert todo.created_at
    assert (tmp_path / "todos.json").exists()


def test_add_increments_next_id(tmp_path):
    storage = JsonTodoStorage(tmp_path / "todos.json")
    first = storage.add("第一件", "")
    second = storage.add("第二件", "")
    assert first.id == 1
    assert second.id == 2


def test_add_persists_across_instances(tmp_path):
    path = tmp_path / "todos.json"
    JsonTodoStorage(path).add("第一件", "")
    todo = JsonTodoStorage(path).add("第二件", "")
    assert todo.id == 2
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["next_id"] == 3
    assert [item["name"] for item in data["todos"]] == ["第一件", "第二件"]
