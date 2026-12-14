# 待办事项新增（Todo Create）实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为内部用户提供一个记录日常待办事项的轻量 FastAPI Web API，本次仅实现「新增待办事项」（`POST /todos`）最小闭环，校验后持久化到 JSON 文件并返回新建结果。

**Architecture:** 轻量分层三单元：`models.py`（Pydantic 数据模型与时间工具）、`storage.py`（JSON 文件的读取、追加、原子写回与自增 ID）、`main.py`（FastAPI 应用工厂与路由）。应用工厂 `create_app(storage_path)` 可注入存储路径，测试用临时目录隔离数据，避免污染真实数据文件。

**Tech Stack:** Python 3.12、FastAPI、Pydantic v2、uvicorn、pytest + httpx（TestClient）、JSON 文件持久化。

## Global Constraints

- 交付形态：FastAPI 同步 Web API（单进程）。
- 数据持久化：单个 JSON 文件 `data/todos.json`；不存在时初始化为 `{"next_id": 1, "todos": []}`。
- 字段规则：`name` 必填（去首尾空格后非空，缺失视为空串）；`description` 可选（缺省 `""`）；自增 `id`（从 1 开始）+ `created_at`（ISO 8601 UTC，格式 `YYYY-MM-DDTHH:MM:SSZ`）。
- 最小闭环：仅 `POST /todos`（创建）。不实现列表/查询/编辑/删除/鉴权。
- API 契约（逐字取自 spec）：
  - 成功 `201`，返回 `{"id": 1, "name": "买牛奶", "description": "下班顺路", "created_at": "2026-12-14T05:30:00Z"}` 结构。
  - `name` 缺失或为空 → `400`，`{"detail": "事项名称不能为空"}`。
  - 存储读取/写入失败 → `500`，`{"detail": "存储失败"}`，不泄露内部细节。
- 并发假设：内部单进程使用，不做文件锁；多进程/多实例并发写入不在本次范围。
- 环境：Python 3.12；依赖 fastapi、uvicorn、pydantic（随 fastapi 安装）、httpx（TestClient 需要）、pytest。
- 本流水线禁止执行者进行任何 Git 写操作（commit/push 等）；提交由 auto-dev 流水线在各阶段完成后统一执行，因此各任务不含 `git commit` 步骤。

## 文件结构总览

- 新建 `requirements.txt` — 运行与测试依赖（固定版本，保证可复现）。
- 新建 `todo_app/__init__.py` — 空包标记，使 `todo_app` 成为可导入的 Python 包。
- 新建 `todo_app/models.py` — `TodoCreate` / `Todo` 数据模型与 `utc_now_iso()` 时间工具。
- 新建 `todo_app/storage.py` — `JsonTodoStorage`：JSON 文件读取、追加、原子写回、ID 自增。
- 新建 `todo_app/main.py` — `create_app()` 应用工厂 + `POST /todos` 路由 + 模块级 `app`。
- 新建 `data/todos.json` — 持久化数据文件，初始内容 `{"next_id": 1, "todos": []}`。
- 新建 `tests/test_models.py` — 模型层单元测试。
- 新建 `tests/test_storage.py` — 存储层单元测试。
- 新建 `tests/test_todo_api.py` — API 集成测试（TestClient + 临时目录）。

---

### Task 1: 项目脚手架与数据模型（models）

**Files:**
- Create: `requirements.txt`
- Create: `todo_app/__init__.py`
- Create: `todo_app/models.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Produces: `utc_now_iso() -> str`（当前 UTC 时间 ISO 8601 字符串）
- Produces: `TodoCreate(name: str = "", description: str = "")`（Pydantic 模型）
- Produces: `Todo(id: int, name: str, description: str, created_at: str)`（Pydantic 模型）

- [ ] **Step 1: 创建 `requirements.txt`**

```
fastapi==0.115.6
uvicorn==0.34.0
pydantic==2.10.4
httpx==0.28.1
pytest==9.1.1
```

- [ ] **Step 2: 安装依赖**

Run: `.venv/bin/python -m pip install -r requirements.txt`

Expected: 成功安装 fastapi / uvicorn / pydantic / httpx（pytest 已存在，跳过或确认满足）。

- [ ] **Step 3: 创建包标记 `todo_app/__init__.py`**

```python
"""待办事项 Web API 包。"""
```

- [ ] **Step 4: 编写失败测试 `tests/test_models.py`**

```python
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
```

- [ ] **Step 5: 运行测试确认失败**

Run: `.venv/bin/python -m pytest tests/test_models.py -v`

Expected: FAIL，报 `ModuleNotFoundError: No module named 'todo_app.models'`（或无法从 `todo_app.models` 导入）。

- [ ] **Step 6: 实现 `todo_app/models.py`**

```python
"""待办事项数据模型与时间工具。"""
from datetime import datetime, timezone

from pydantic import BaseModel


def utc_now_iso() -> str:
    """返回当前 UTC 时间的 ISO 8601 字符串（秒精度）。"""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class TodoCreate(BaseModel):
    """创建待办事项的请求体。name 缺失时默认为空串，由路由做非空校验。"""

    name: str = ""
    description: str = ""


class Todo(BaseModel):
    """已持久化的待办事项。"""

    id: int
    name: str
    description: str
    created_at: str
```

- [ ] **Step 7: 运行测试确认通过**

Run: `.venv/bin/python -m pytest tests/test_models.py -v`

Expected: PASS（4 passed）。

---

### Task 2: JSON 存储层（storage）

**Files:**
- Create: `todo_app/storage.py`
- Test: `tests/test_storage.py`

**Interfaces:**
- Consumes: `from .models import Todo, utc_now_iso`（Task 1）
- Produces: `JsonTodoStorage(path: str | Path | None = None)`，默认路径 `data/todos.json`
  - `add(name: str, description: str) -> Todo`：读取 → 生成 `id = next_id` 并自增 → 追加 → 原子写回 → 返回 `Todo`

- [ ] **Step 1: 编写失败测试 `tests/test_storage.py`**

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/bin/python -m pytest tests/test_storage.py -v`

Expected: FAIL，报 `ModuleNotFoundError: No module named 'todo_app.storage'`。

- [ ] **Step 3: 实现 `todo_app/storage.py`**

```python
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
        data.setdefault("next_id", 1)
        data.setdefault("todos", [])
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/bin/python -m pytest tests/test_storage.py -v`

Expected: PASS（3 passed）。

---

### Task 3: FastAPI 应用与 POST /todos 路由

**Files:**
- Create: `todo_app/main.py`
- Create: `data/todos.json`
- Test: `tests/test_todo_api.py`

**Interfaces:**
- Consumes: `Todo`, `TodoCreate`（Task 1）；`JsonTodoStorage`（Task 2）
- Produces: `create_app(storage_path: str | Path | None = None) -> FastAPI`；模块级 `app = create_app()`

- [ ] **Step 1: 编写失败测试 `tests/test_todo_api.py`**

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/bin/python -m pytest tests/test_todo_api.py -v`

Expected: FAIL，报 `ModuleNotFoundError: No module named 'todo_app.main'`。

- [ ] **Step 3: 实现 `todo_app/main.py`**

```python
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
```

- [ ] **Step 4: 创建初始数据文件 `data/todos.json`**

```json
{
  "next_id": 1,
  "todos": []
}
```

- [ ] **Step 5: 运行测试确认通过**

Run: `.venv/bin/python -m pytest tests/test_todo_api.py -v`

Expected: PASS（6 passed）。

---

### Task 4: 全量验证与手工冒烟

**Files:**
- 无新增/修改（仅验证）

**Interfaces:**
- Consumes: 全部 Task 1–3 产物

- [ ] **Step 1: 运行完整测试套件**

Run: `.venv/bin/python -m pytest tests/ -v`

Expected: PASS（`test_models.py` 4 + `test_storage.py` 3 + `test_todo_api.py` 6 = 13 passed）。

- [ ] **Step 2: 启动服务并手工冒烟**

Run（终端 A）: `.venv/bin/python -m uvicorn todo_app.main:app --port 8000`

Run（终端 B）:
```bash
curl -s -X POST http://127.0.0.1:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"name":"买牛奶","description":"下班顺路"}'
```

Expected: `{"id":1,"name":"买牛奶","description":"下班顺路","created_at":"2026-12-14T05:30:00Z"}`（`created_at` 为当前 UTC 时间）。

- [ ] **Step 3: 校验空名称契约并停止服务**

Run:
```bash
curl -s -X POST http://127.0.0.1:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"name":"   "}'
```

Expected: `{"detail":"事项名称不能为空"}`（HTTP 400）。随后在终端 A 用 Ctrl+C 停止服务。

---

## 验收核对（Self-Review）

- Spec §5 API 契约 → Task 3 的 6 个测试覆盖 201/400/500 全部契约。
- Spec §6 数据模型与持久化 → Task 1（模型）、Task 2（`next_id` 自增、不存在初始化、原子写回）覆盖。
- Spec §7 错误处理 → 400 由路由显式空串校验，500 由 `except (OSError, ValueError)` 统一捕获并隐藏内部细节，测试 `test_create_todo_storage_failure` 覆盖。
- Spec §8 测试策略 4 项 → 分别对应 `test_create_todo_success`、`test_create_todo_blank_name`/`test_create_todo_missing_name`、`test_create_todo_optional_description`、`test_create_todo_persists`。
- Spec §9 范围外（YAGNI）→ 本计划未引入列表/查询/编辑/删除/鉴权/数据库/并发锁，与 spec 一致。
- 类型一致性：`storage.add(name, description) -> Todo` 在 Task 2 定义、Task 3 调用签名一致；`TodoCreate`/`Todo` 字段名在 Task 1 定义并被 Task 2、3 复用一致。
