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
