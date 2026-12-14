"""POST /todos API 测试（FastAPI TestClient + 临时目录）。"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from todo_app.main import create_app


def make_client(tmp_path: Path):
    storage_path = tmp_path / "todos.json"
    return TestClient(create_app(storage_path)), storage_path


def test_create_todo_success(tmp_path):
    client, _ = make_client(tmp_path)
    resp = client.post("/todos", json={"name": "买牛奶", "description": "下班顺路"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] == 1
    assert body["name"] == "买牛奶"
    assert body["description"] == "下班顺路"
    assert "created_at" in body


def test_create_todo_blank_name(tmp_path):
    client, _ = make_client(tmp_path)
    resp = client.post("/todos", json={"name": "   "})
    assert resp.status_code == 400
    assert resp.json() == {"detail": "事项名称不能为空"}


def test_create_todo_missing_name(tmp_path):
    client, _ = make_client(tmp_path)
    resp = client.post("/todos", json={"description": "没有名称"})
    assert resp.status_code == 400
    assert resp.json() == {"detail": "事项名称不能为空"}


def test_create_todo_optional_description(tmp_path):
    client, _ = make_client(tmp_path)
    resp = client.post("/todos", json={"name": "写周报"})
    assert resp.status_code == 201
    assert resp.json()["description"] == ""


def test_create_todo_persists(tmp_path):
    client, storage_path = make_client(tmp_path)
    client.post("/todos", json={"name": "第一件"})
    client.post("/todos", json={"name": "第二件"})
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert data["next_id"] == 3
    assert [item["id"] for item in data["todos"]] == [1, 2]


def test_create_todo_storage_failure(tmp_path):
    # 将存储路径设为一个目录，读取时触发 OSError，验证 500 契约
    bad_path = tmp_path / "todos.json"
    bad_path.mkdir()
    client = TestClient(create_app(bad_path))
    resp = client.post("/todos", json={"name": "买牛奶"})
    assert resp.status_code == 500
    assert resp.json() == {"detail": "存储失败"}


def test_create_todo_corrupt_structure(tmp_path):
    storage_path = tmp_path / "todos.json"
    storage_path.write_text("[]", encoding="utf-8")
    client = TestClient(create_app(storage_path))
    resp = client.post("/todos", json={"name": "买牛奶"})
    assert resp.status_code == 500
    assert resp.json() == {"detail": "存储失败"}
