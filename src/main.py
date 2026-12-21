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
            elif "请求参数不合法" not in messages:
                messages.append("请求参数不合法")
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
