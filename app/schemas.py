from datetime import datetime

from pydantic import BaseModel, Field

from app.enums import TaskStatus


class ResponseModel(BaseModel):
    code: int = 0
    message: str = "ok"
    data: dict


class TextToSpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    style_code: str = Field(min_length=1, max_length=64)
    format: str = Field(default="wav", pattern="^(mp3|wav)$")
    batch_size: int = Field(default=1, ge=1, le=100)
    user_id: int | None = None


class TaskListItem(BaseModel):
    id: int
    task_no: str
    status: TaskStatus
    retry_count: int
    created_at: datetime


class VoiceFileItem(BaseModel):
    id: int
    task_id: int
    file_name: str
    file_url: str
    file_size: int
    duration_ms: int
    format: str
    created_at: datetime
