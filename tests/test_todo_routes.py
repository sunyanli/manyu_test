from datetime import datetime


def test_create_todo_success(client):
    response = client.post("/api/todos", json={"name": "写周报", "description": "汇总本周进展"})

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["id"] >= 1
    assert body["name"] == "写周报"
    assert body["description"] == "汇总本周进展"
    assert datetime.fromisoformat(body["created_at"]) is not None


def test_create_todo_without_description_defaults_to_empty(client):
    response = client.post("/api/todos", json={"name": "倒垃圾"})

    assert response.status_code == 201
    assert response.json()["description"] == ""


def test_create_todo_strips_surrounding_whitespace(client):
    response = client.post("/api/todos", json={"name": "  买牛奶  ", "description": "  周末采购  "})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "买牛奶"
    assert body["description"] == "周末采购"


def test_create_todo_name_exactly_100_chars_is_valid(client):
    response = client.post("/api/todos", json={"name": "字" * 100})

    assert response.status_code == 201


def test_create_todo_missing_name_returns_422(client):
    response = client.post("/api/todos", json={"description": "没有名称"})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "缺少必填字段：name"


def test_create_todo_blank_name_returns_422(client):
    response = client.post("/api/todos", json={"name": "   "})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "事项名称不能为空"


def test_create_todo_name_too_long_returns_422(client):
    response = client.post("/api/todos", json={"name": "字" * 101})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "事项名称不能超过100个字符"


def test_create_todo_description_too_long_returns_422(client):
    response = client.post("/api/todos", json={"name": "买牛奶", "description": "字" * 2001})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "事项描述不能超过2000个字符"


def test_create_todo_name_not_string_returns_422(client):
    response = client.post("/api/todos", json={"name": 123})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "请求参数不合法"
