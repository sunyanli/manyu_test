# Todo Creation Feature Implementation Plan（待办事项新增）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为内部用户提供「新增待办事项」REST API（`POST /api/todos`），录入事项名称与描述并持久化到 SQLite —— 本阶段仅实现创建（最小闭环），不含列表/查询/更新/删除/完成，也不含认证授权。

**Architecture:** 分层 Python 后端：FastAPI 路由 → TodoService（创建逻辑）→ SQLAlchemy 2.0 ORM 模型 → SQLite。采用同步 SQLAlchemy 会话（不引入 aiosqlite/pytest-asyncio，最小化依赖与测试复杂度），数据库会话经 FastAPI 依赖注入提供；统一异常处理器把校验错误格式化为 `{code, message}`（沿用本仓库 login-feature 计划确立的错误响应约定）。测试为每个测试函数创建独立的内存 SQLite（`StaticPool`），完全隔离、可重复。

**Tech Stack:** Python 3.12（仓库根目录 `.venv` 虚拟环境）、FastAPI 0.115.6、SQLAlchemy 2.0.36（同步）、SQLite、pydantic-settings 2.7.0、uvicorn 0.34.0、pytest 8.3.4 + httpx 0.28.1（测试）

> 本计划中的全部源码与测试代码已在 Python 3.12.3 + 上述固定版本依赖环境中预先验证通过（18 个测试全部通过 + 真实 uvicorn 服务冒烟：201 创建成功、422 校验拒绝）。执行者可逐字落地。

## Global Constraints

- 范围（严格）：仅「新增待办事项」；本阶段不实现列表/查询/更新/删除/完成、不实现认证鉴权（目标用户为内部用户，登录能力由 `.agents/plans/login-feature.md` 单独覆盖）、不实现分页与搜索
- 任务字段仅两个：`name`（必填；去除首尾空白后非空；≤100 字符）、`description`（可选；≤2000 字符；缺省为空字符串 `""`）；两字段入库前统一 strip 首尾空白
- 创建成功：HTTP 201，响应体为创建后的完整事项 JSON：`{"id": int, "name": str, "description": str, "created_at": "<ISO-8601>"}`
- 校验失败：HTTP 422，响应体 `{"code": "VALIDATION_ERROR", "message": "<中文用户可读文案>"}`
- `id`：数据库自增主键；`created_at`：由服务端生成，UTC（SQLite 存储为 naive UTC，序列化结果无时区后缀）
- 存储：SQLite 单文件 `dev.db`（开发环境），连接串来自 `Settings.DATABASE_URL`，可被 `.env` 或环境变量覆盖
- 面向用户的错误文案一律使用中文；代码标识符与 API 字段名使用英文 snake_case
- 测试隔离：每个测试函数使用独立的内存 SQLite（`sqlite://` + `StaticPool` + `connect_args={"check_same_thread": False}`），测试之间互不共享数据
- 测试不启动真实 lifespan（不使用 `with TestClient(app)`），因此测试运行不会在仓库产生 `dev.db`
- 依赖固定版本写入 `requirements.txt`，通过仓库根目录 `.venv` 虚拟环境安装（Ubuntu 24.04 的系统 pip 受 PEP 668 `externally-managed-environment` 限制，禁止直接系统级安装）
- 不改动仓库既有文件：`hello.py`、`cred-helper-test.txt`、`.agents/plans/login-feature.md`
- 版本提交由本流水线在各阶段自动完成（沿用 `[auto-dev] …` 提交惯例），计划内不包含人工 git 提交步骤
- 新增忽略规则（`.gitignore`）：`__pycache__/`、`*.pyc`、`.pytest_cache/`、`.venv/`、`dev.db`、`.env`

## File Structure

```
.
├── .gitignore                    # 新增：忽略 venv/缓存/开发数据库
├── requirements.txt              # 新增：固定版本依赖清单
├── src/
│   ├── __init__.py
│   ├── config.py                 # Settings（DATABASE_URL，.env 可覆盖）
│   ├── db.py                     # engine、SessionLocal、Base、get_db 依赖
│   ├── main.py                   # create_app 工厂、lifespan 建表、统一校验异常处理
│   ├── models/
│   │   ├── __init__.py
│   │   └── todo.py               # Todo ORM 模型（id/name/description/created_at）
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── todo_schemas.py       # TodoCreateRequest（校验）/ TodoResponse
│   ├── services/
│   │   ├── __init__.py
│   │   └── todo_service.py       # create_todo(db, name, description) -> Todo
│   └── routes/
│       ├── __init__.py
│       └── todo_routes.py        # POST /api/todos
└── tests/
    ├── __init__.py
    ├── conftest.py               # db_engine / db_session / client fixtures
    ├── test_main.py              # 应用工厂与 DB fixture 冒烟
    ├── test_todo_model.py        # ORM 模型持久化
    ├── test_todo_service.py      # 创建服务逻辑
    ├── test_todo_routes.py       # HTTP 接口（含校验错误）
    └── test_acceptance.py        # 最小闭环验收
```

---

## Task 1: Project Scaffolding & Configuration（脚手架与配置）

**Files:**
- Create: `requirements.txt`
- Create: `.gitignore`
- Create: `src/__init__.py`（空文件）
- Create: `src/config.py`
- Create: `src/db.py`
- Create: `src/main.py`
- Create: `tests/__init__.py`（空文件）
- Create: `tests/conftest.py`
- Create: `tests/test_main.py`

**Interfaces:**
- Consumes: 无（首个任务）
- Produces: `Settings` 类（字段 `DATABASE_URL: str = "sqlite:///./dev.db"`）及模块级单例 `settings`（`src/config.py`）
- Produces: `Base`（`DeclarativeBase` 子类）、`engine`、`SessionLocal`、`get_db() -> Generator[Session, None, None]`（`src/db.py`）
- Produces: `create_app() -> FastAPI`（`title="待办事项服务"`、`version="0.1.0"`、含 `lifespan`）及模块级 `app`（`src/main.py`）
- Produces: pytest fixtures `db_engine`（内存 SQLite `Engine`）与 `db_session`（`Session`）（`tests/conftest.py`）

- [ ] **Step 1: Write requirements.txt**

```
fastapi==0.115.6
uvicorn==0.34.0
sqlalchemy==2.0.36
pydantic-settings==2.7.0
pytest==8.3.4
httpx==0.28.1
```

- [ ] **Step 2: Write .gitignore**

```
__pycache__/
*.pyc
.pytest_cache/
.venv/
dev.db
.env
```

- [ ] **Step 3: Create venv and install dependencies**

在仓库根目录执行（只需执行一次；网络读取超时时重试同一命令即可）：

```bash
python3 -m venv .venv
.venv/bin/pip install --no-cache-dir --timeout 120 --retries 5 -r requirements.txt
```

Expected: 命令退出码 0，无报错。

- [ ] **Step 4: Write the failing tests（tests/conftest.py + tests/test_main.py）**

`tests/conftest.py`：

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.db import Base


@pytest.fixture()
def db_engine() -> Engine:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine) -> Session:
    TestingSessionLocal = sessionmaker(
        bind=db_engine, autocommit=False, autoflush=False
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
```

`tests/test_main.py`：

```python
from fastapi import FastAPI
from sqlalchemy import text

from src.main import create_app


def test_create_app_returns_fastapi_instance():
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title == "待办事项服务"


def test_db_session_fixture_executes_queries(db_session):
    result = db_session.execute(text("SELECT 1")).scalar()
    assert result == 1
```

- [ ] **Step 5: Run tests to verify they fail**

```bash
.venv/bin/python -m pytest tests/test_main.py -v
```

Expected: FAIL/ERROR —— `ModuleNotFoundError: No module named 'src'`（src 尚不存在）。

- [ ] **Step 6: Write minimal implementation**

`src/__init__.py`、`tests/__init__.py` 为空文件。

`src/config.py`：

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./dev.db"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
```

`src/db.py`：

```python
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.config import settings


class Base(DeclarativeBase):
    pass


connect_args = (
    {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
)

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

`src/main.py`（本任务先不含路由与异常处理，Task 3 再扩展）：

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.db import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="待办事项服务", version="0.1.0", lifespan=lifespan)
    return app


app = create_app()
```

- [ ] **Step 7: Run tests to verify they pass**

```bash
.venv/bin/python -m pytest tests/test_main.py -v
```

Expected: `2 passed`。

---
## Task 2: Todo Model & Creation Service（数据模型与创建服务）

**Files:**
- Create: `src/models/__init__.py`（空文件）
- Create: `src/models/todo.py`
- Create: `src/services/__init__.py`（空文件）
- Create: `src/services/todo_service.py`
- Create: `tests/test_todo_model.py`
- Create: `tests/test_todo_service.py`

**Interfaces:**
- Consumes: `Base`（`src/db.py`，Task 1）；`db_session` fixture（`tests/conftest.py`，Task 1）
- Produces: `Todo` ORM 模型（表名 `todos`）：`id: Mapped[int]`（自增主键）、`name: Mapped[str]`、`description: Mapped[str]`（默认 `""`）、`created_at: Mapped[datetime]`
- Produces: `create_todo(db: Session, name: str, description: str = "") -> Todo`（`src/services/todo_service.py`）—— 持久化并返回带 `id`/`created_at` 的 Todo

- [ ] **Step 1: Write the failing tests（tests/test_todo_model.py）**

```python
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
```

- [ ] **Step 2: Write the failing tests（tests/test_todo_service.py）**

```python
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
```

- [ ] **Step 3: Run tests to verify they fail**

```bash
.venv/bin/python -m pytest tests/test_todo_model.py tests/test_todo_service.py -v
```

Expected: ERROR —— `ModuleNotFoundError: No module named 'src.models'`（模块尚不存在）。

- [ ] **Step 4: Write minimal implementation**

`src/models/__init__.py`、`src/services/__init__.py` 为空文件。

`src/models/todo.py`：

```python
from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base


class Todo(Base):
    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(String(2000), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
```

`src/services/todo_service.py`：

```python
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.todo import Todo


def create_todo(db: Session, name: str, description: str = "") -> Todo:
    """新增一条待办事项并持久化，返回持久化后的 Todo。"""
    todo = Todo(
        name=name,
        description=description,
        created_at=datetime.now(timezone.utc),
    )
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
.venv/bin/python -m pytest tests/test_todo_model.py tests/test_todo_service.py -v
```

Expected: `6 passed`。

---

## Task 3: Todo Schemas, Route & Unified Validation Errors（接口与统一校验错误）

**Files:**
- Create: `src/schemas/__init__.py`（空文件）
- Create: `src/schemas/todo_schemas.py`
- Create: `src/routes/__init__.py`（空文件）
- Create: `src/routes/todo_routes.py`
- Modify: `src/main.py`（注册路由 + 统一校验异常处理器，完整内容见 Step 4）
- Modify: `tests/conftest.py`（新增 `client` fixture，完整内容见 Step 4）
- Create: `tests/test_todo_routes.py`

**Interfaces:**
- Consumes: `create_todo(db, name, description) -> Todo`（Task 2）；`get_db()`（Task 1）；`create_app() -> FastAPI`（Task 1）
- Produces: `TodoCreateRequest`（`name: str` 必填、`description: str = ""`，含中文校验文案）与 `TodoResponse`（`id: int, name: str, description: str, created_at: datetime`，`from_attributes=True`）（`src/schemas/todo_schemas.py`）
- Produces: 常量 `NAME_MAX_LENGTH = 100`、`DESCRIPTION_MAX_LENGTH = 2000`（`src/schemas/todo_schemas.py`）
- Produces: `router: APIRouter`（`prefix="/api/todos"`），端点 `POST ""` → 201 + `TodoResponse`
- Produces: pytest fixture `client`（`TestClient`，已 override `get_db` 指向测试内存库）（`tests/conftest.py`）
- Produces: 统一校验错误响应：422 + `{"code": "VALIDATION_ERROR", "message": "…"}`（`src/main.py` 异常处理器）

- [ ] **Step 1: Write the failing tests（tests/test_todo_routes.py）**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
.venv/bin/python -m pytest tests/test_todo_routes.py -v
```

Expected: ERROR —— `fixture 'client' not found`（conftest 尚未提供 `client` fixture）。

- [ ] **Step 3: Write schemas and route**

`src/schemas/__init__.py`、`src/routes/__init__.py` 为空文件。

`src/schemas/todo_schemas.py`：

```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

NAME_MAX_LENGTH = 100
DESCRIPTION_MAX_LENGTH = 2000


class TodoCreateRequest(BaseModel):
    name: str
    description: str = ""

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("事项名称不能为空")
        if len(stripped) > NAME_MAX_LENGTH:
            raise ValueError(f"事项名称不能超过{NAME_MAX_LENGTH}个字符")
        return stripped

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) > DESCRIPTION_MAX_LENGTH:
            raise ValueError(f"事项描述不能超过{DESCRIPTION_MAX_LENGTH}个字符")
        return stripped


class TodoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    created_at: datetime
```

`src/routes/todo_routes.py`：

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.db import get_db
from src.schemas.todo_schemas import TodoCreateRequest, TodoResponse
from src.services.todo_service import create_todo

router = APIRouter(prefix="/api/todos", tags=["todos"])


@router.post(
    "",
    response_model=TodoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="新增待办事项",
)
def create_todo_endpoint(
    payload: TodoCreateRequest,
    db: Session = Depends(get_db),
) -> TodoResponse:
    todo = create_todo(db=db, name=payload.name, description=payload.description)
    return TodoResponse.model_validate(todo)
```

- [ ] **Step 4: Update src/main.py and tests/conftest.py（完整文件内容）**

`src/main.py`（完整替换为以下内容）：

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.db import Base, engine
from src.routes.todo_routes import router as todo_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        messages: list[str] = []
        for error in exc.errors():
            if error.get("type") == "missing":
                loc = [str(part) for part in error.get("loc", [])]
                if loc and loc[0] == "body":
                    loc = loc[1:]
                messages.append(f"缺少必填字段：{'.'.join(loc)}")
                continue
            msg = error.get("msg", "")
            if msg.startswith("Value error, "):
                msg = msg[len("Value error, "):]
            messages.append(msg)
        return JSONResponse(
            status_code=422,
            content={
                "code": "VALIDATION_ERROR",
                "message": "；".join(messages) or "请求参数不合法",
            },
        )


def create_app() -> FastAPI:
    app = FastAPI(title="待办事项服务", version="0.1.0", lifespan=lifespan)
    register_exception_handlers(app)
    app.include_router(todo_router)
    return app


app = create_app()
```

`tests/conftest.py`（完整替换为以下内容）：

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.db import Base, get_db
from src.main import create_app


@pytest.fixture()
def db_engine() -> Engine:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine) -> Session:
    TestingSessionLocal = sessionmaker(
        bind=db_engine, autocommit=False, autoflush=False
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_engine: Engine) -> TestClient:
    TestingSessionLocal = sessionmaker(
        bind=db_engine, autocommit=False, autoflush=False
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
.venv/bin/python -m pytest tests/test_todo_routes.py -v
```

Expected: `8 passed`。

再运行此前全部测试确认无回归：

```bash
.venv/bin/python -m pytest tests/ -v
```

Expected: `16 passed`（Task 1 的 2 个 + Task 2 的 6 个 + 本任务 8 个）。

---
## Task 4: Acceptance Tests & Real Service Smoke（验收与真实服务冒烟）

**Files:**
- Create: `tests/test_acceptance.py`

**Interfaces:**
- Consumes: `client` / `db_session` fixtures（Task 1/3）；`Todo` 模型（Task 2）；`POST /api/todos`（Task 3）
- Produces: 最小闭环验收测试（仅创建）与真实 uvicorn 服务的冒烟验证步骤

- [ ] **Step 1: Write acceptance tests（tests/test_acceptance.py）**

```python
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
```

- [ ] **Step 2: Run the full test suite**

```bash
.venv/bin/python -m pytest tests/ -v
```

Expected: `18 passed`（验收测试验证已完成的创建能力，应直接通过）。

- [ ] **Step 3: 启动真实服务并冒烟验证（真实执行路径）**

在仓库根目录执行：

```bash
.venv/bin/python -m uvicorn src.main:app --port 8000 > /tmp/uvicorn-smoke.log 2>&1 &
SERVER_PID=$!
for i in $(seq 1 10); do
  curl -s -o /dev/null http://127.0.0.1:8000/docs && break
  sleep 1
done
.venv/bin/python - <<'EOF'
import httpx

resp = httpx.post("http://127.0.0.1:8000/api/todos", json={"name": "冒烟测试", "description": "真实服务验证"})
print("status:", resp.status_code)
print("body:", resp.json())
assert resp.status_code == 201
assert resp.json()["name"] == "冒烟测试"
assert resp.json()["description"] == "真实服务验证"

bad = httpx.post("http://127.0.0.1:8000/api/todos", json={"name": "   "})
print("bad:", bad.status_code, bad.json())
assert bad.status_code == 422
assert bad.json()["code"] == "VALIDATION_ERROR"
print("SMOKE OK")
EOF
kill $SERVER_PID
rm -f dev.db
```

Expected 输出（`created_at` 为当时时间，其余逐字一致）：

```
status: 201
body: {'id': 1, 'name': '冒烟测试', 'description': '真实服务验证', 'created_at': '2026-12-21T03:05:58.224841'}
bad: 422 {'code': 'VALIDATION_ERROR', 'message': '事项名称不能为空'}
SMOKE OK
```

说明：真实服务由 lifespan 在启动时对 `dev.db` 建表，冒烟结束 `kill` 服务并 `rm -f dev.db` 清理（`dev.db` 亦已被 `.gitignore` 忽略）。

---

## Self-Review

### 1. Spec Coverage Check

| Spec 项 | 覆盖任务 |
|---|---|
| 目标：帮助用户记录日常待办事项 | Task 2（持久化）+ Task 3（HTTP 创建入口）+ Task 4（验收） |
| 核心功能：新增待办事项 | Task 3（`POST /api/todos`，201 创建回执） |
| 任务信息：事项名称和描述 | Task 2（`name`/`description` 字段）+ Task 3（中文校验：必填/非空/长度上限/strip） |
| 目标用户：内部用户 | Global Constraints（不引入认证；登录由 login-feature 计划单独覆盖） |
| 最小闭环：仅创建 | Global Constraints（显式排除列表/更新/删除/完成/认证/分页）+ Task 4 验收（仅创建回执 + 拒绝不落库） |

无缺口。

### 2. Placeholder Scan

计划中无 "TBD"、"TODO"、"implement later"、"补充适当的错误处理" 等占位模式；所有代码步骤均包含完整可运行代码与确切命令及预期输出。全部代码已在 Python 3.12.3 + 固定版本依赖环境中预验证：18/18 测试通过，真实 uvicorn 冒烟（201/422）通过。

### 3. Type Consistency

- `create_todo(db: Session, name: str, description: str = "") -> Todo` —— Task 2 定义，Task 3 路由调用一致
- `Todo` 字段 `id: Mapped[int]` / `name: Mapped[str]` / `description: Mapped[str]` / `created_at: Mapped[datetime]` —— Task 2 定义，Task 3 `TodoResponse`（`id: int, name: str, description: str, created_at: datetime`）一致
- `get_db() -> Generator[Session, None, None]` —— Task 1 定义，Task 3 `Depends(get_db)` 与 conftest `dependency_overrides[get_db]` 一致
- `create_app() -> FastAPI`（`title="待办事项服务"`）—— Task 1 定义，Task 3 扩展（注册路由与异常处理器），Task 1/3 测试断言一致
- `TodoCreateRequest.name: str`、`description: str = ""` —— Task 3 定义，路由入参与全部测试请求体一致
- `NAME_MAX_LENGTH = 100` / `DESCRIPTION_MAX_LENGTH = 2000` —— 仅在 `src/schemas/todo_schemas.py` 定义一处，校验文案由常量插值生成，与测试断言的「100 个字符」「2000 个字符」一致
- fixtures `db_engine` / `db_session` / `client` 命名与参数在 Task 1、Task 2、Task 3、Task 4 间一致

---

## Execution Handoff

计划已完成并保存至 `.agents/plans/todo-creation.md`。执行方式（本流水线为全自动，无需人工选择；下一阶段 coding 直接按下述推荐方式执行）：

1. **Subagent-Driven（推荐）** — REQUIRED SUB-SKILL: superpowers:subagent-driven-development：每个 Task 派发独立子代理执行，任务间两阶段评审
2. **Inline Execution** — REQUIRED SUB-SKILL: superpowers:executing-plans：本会话内按 checkpoint 批量执行

执行时从 Task 1 顺序推进，勾选完成步骤；版本提交由流水线各阶段自动完成。
