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
