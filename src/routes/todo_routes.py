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
