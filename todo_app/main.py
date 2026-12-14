"""FastAPI 应用与 POST /todos 路由。"""
from pathlib import Path

from fastapi import FastAPI, HTTPException

from .models import Todo, TodoCreate
from .storage import JsonTodoStorage


def create_app(storage_path: str | Path | None = None) -> FastAPI:
    """创建 FastAPI 应用；storage_path 可注入以便测试隔离数据。"""
    app = FastAPI(title="Todo API")
    storage = JsonTodoStorage(storage_path)

    @app.post("/todos", status_code=201, response_model=Todo)
    def create_todo(payload: TodoCreate) -> Todo:
        name = payload.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="事项名称不能为空")
        try:
            return storage.add(name, payload.description)
        except (OSError, ValueError):
            raise HTTPException(status_code=500, detail="存储失败") from None

    return app


app = create_app()
