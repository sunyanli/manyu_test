"""JSON 文件持久化存储。"""
import json
import os
from pathlib import Path

from .models import Todo, utc_now_iso


class JsonTodoStorage:
    """将待办事项追加写入单个 JSON 文件（自增 ID）。"""

    def __init__(self, path: str | Path | None = None) -> None:
        if path is None:
            path = Path(__file__).resolve().parent.parent / "data" / "todos.json"
        self.path = Path(path)

    def _read(self) -> dict:
        if not self.path.exists():
            return {"next_id": 1, "todos": []}
        with self.path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("storage data must be an object")
        data.setdefault("next_id", 1)
        data.setdefault("todos", [])
        if not isinstance(data["next_id"], int):
            raise ValueError("storage next_id must be an integer")
        if not isinstance(data["todos"], list):
            raise ValueError("storage todos must be a list")
        return data

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_name(self.path.name + ".tmp")
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, self.path)

    def add(self, name: str, description: str) -> Todo:
        data = self._read()
        todo = Todo(
            id=data["next_id"],
            name=name,
            description=description,
            created_at=utc_now_iso(),
        )
        data["todos"].append(todo.model_dump())
        data["next_id"] += 1
        self._write(data)
        return todo
