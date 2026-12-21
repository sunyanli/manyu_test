"""验收测试：最小闭环 —— 仅创建待办事项。"""

from datetime import datetime

from sqlalchemy import func, select

from src.models.todo import Todo


def test_minimum_loop_create_todo_with_name_and_description(client):
    """内部用户录入一条日常待办（名称+描述），系统返回创建成功回执。"""
    response = client.post(
        "/api/todos",
        json={"name": "给团队发周报提醒", "description": "周五 17:00 前发送"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["name"] == "给团队发周报提醒"
    assert body["description"] == "周五 17:00 前发送"
    assert datetime.fromisoformat(body["created_at"]) is not None


def test_minimum_loop_rejects_todo_without_name(client, db_session):
    """缺少有效事项名称的请求被拒绝，且不落库。"""
    response = client.post("/api/todos", json={"name": "   "})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "事项名称不能为空"

    total = db_session.scalar(select(func.count()).select_from(Todo))
    assert total == 0
