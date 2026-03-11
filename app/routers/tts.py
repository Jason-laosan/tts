from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.enums import TaskStatus
from app.models import VoiceFile, VoiceStyle, VoiceTask
from app.schemas import ResponseModel, TextToSpeechRequest
from app.services.queue import enqueue_task


router = APIRouter(prefix="/api/tts", tags=["tts"])


def ok(data: dict) -> ResponseModel:
    """Build unified success response payload."""
    return ResponseModel(data=data)


@router.post("/text-to-speech", response_model=ResponseModel)
async def text_to_speech(payload: TextToSpeechRequest) -> ResponseModel:
    """Create a TTS task and enqueue it for asynchronous processing."""
    style = await VoiceStyle.filter(code=payload.style_code, is_enabled=True).first()
    if not style:
        raise HTTPException(status_code=400, detail="voice style not found or disabled")

    task = await VoiceTask.create(
        task_no=f"TTS-{uuid4().hex[:16]}",
        user_id=payload.user_id,
        style=style,
        input_text=payload.text,
        batch_size=payload.batch_size,
        output_format=payload.format,
        status=TaskStatus.PENDING,
    )
    await enqueue_task(task.id)
    return ok({"task_id": task.id, "status": task.status})


@router.get("/voice-styles", response_model=ResponseModel)
async def voice_styles() -> ResponseModel:
    """Return all enabled voice styles."""
    styles = await VoiceStyle.filter(is_enabled=True).all().values("id", "code", "name", "description")
    return ok({"items": styles})


@router.get("/voice-tasks", response_model=ResponseModel)
async def voice_tasks() -> ResponseModel:
    """Return task list ordered by newest first."""
    tasks = await VoiceTask.all().order_by("-id").values(
        "id",
        "task_no",
        "output_format",
        "status",
        "retry_count",
        "error_message",
        "created_at",
        "finished_at",
    )
    return ok({"items": tasks})


@router.get("/voice-tasks/{task_id}", response_model=ResponseModel)
async def voice_task_detail(task_id: int) -> ResponseModel:
    """Return task detail and associated generated files."""
    task_obj = await VoiceTask.filter(id=task_id).first()
    task = (
        {
            "id": task_obj.id,
            "task_no": task_obj.task_no,
            "output_format": task_obj.output_format,
            "status": task_obj.status,
            "retry_count": task_obj.retry_count,
            "error_message": task_obj.error_message,
            "created_at": task_obj.created_at,
            "updated_at": task_obj.updated_at,
            "started_at": task_obj.started_at,
            "finished_at": task_obj.finished_at,
        }
        if task_obj
        else None
    )
    if not task:
        raise HTTPException(status_code=404, detail="task not found")

    files = await VoiceFile.filter(task_id=task_id).all().values(
        "id", "file_name", "file_url", "file_size", "duration_ms", "format", "created_at"
    )
    task["files"] = files
    return ok(task)


@router.post("/voice-tasks/{task_id}/cancel", response_model=ResponseModel)
async def cancel_task(task_id: int) -> ResponseModel:
    """Cancel a task when it is still pending or running."""
    task = await VoiceTask.filter(id=task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    if task.status not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
        raise HTTPException(status_code=400, detail="task status cannot cancel")
    task.status = TaskStatus.CANCELED
    task.finished_at = datetime.utcnow()
    await task.save(update_fields=["status", "finished_at", "updated_at"])
    return ok({"task_id": task.id, "status": task.status})


@router.post("/voice-tasks/{task_id}/retry", response_model=ResponseModel)
async def retry_task(task_id: int) -> ResponseModel:
    """Reset a failed task and enqueue it again."""
    task = await VoiceTask.filter(id=task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    if task.status != TaskStatus.FAILED:
        raise HTTPException(status_code=400, detail="only failed task can retry")

    task.status = TaskStatus.PENDING
    task.error_message = None
    task.retry_count += 1
    task.started_at = None
    task.finished_at = None
    await task.save(
        update_fields=["status", "error_message", "retry_count", "started_at", "finished_at", "updated_at"]
    )
    await enqueue_task(task.id)
    return ok({"task_id": task.id, "status": task.status})


@router.post("/voice-tasks/{task_id}/delete", response_model=ResponseModel)
async def delete_task(task_id: int) -> ResponseModel:
    """Delete one task and its related output files."""
    task = await VoiceTask.filter(id=task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    file_records = await VoiceFile.filter(task_id=task_id).all()
    for item in file_records:
        path = Path(item.file_url)
        if path.exists():
            path.unlink()
        await item.delete()
    await task.delete()
    return ok({"task_id": task_id, "deleted": True})


@router.get("/voice-files", response_model=ResponseModel)
async def voice_files() -> ResponseModel:
    """Return generated file records ordered by newest first."""
    files = await VoiceFile.all().order_by("-id").values(
        "id", "task_id", "file_name", "file_url", "file_size", "duration_ms", "format", "created_at"
    )
    return ok({"items": files})


@router.get("/voice-files/{file_id}", response_model=ResponseModel)
async def voice_file_detail(file_id: int) -> ResponseModel:
    """Return detail of a generated audio file record."""
    item_obj = await VoiceFile.filter(id=file_id).first()
    item = (
        {
            "id": item_obj.id,
            "task_id": item_obj.task_id,
            "file_name": item_obj.file_name,
            "file_url": item_obj.file_url,
            "file_size": item_obj.file_size,
            "duration_ms": item_obj.duration_ms,
            "format": item_obj.format,
            "created_at": item_obj.created_at,
        }
        if item_obj
        else None
    )
    if not item:
        raise HTTPException(status_code=404, detail="file not found")
    return ok(item)


@router.get("/voice-files/{file_id}/download")
async def download(file_id: int) -> FileResponse:
    """Download a generated audio file by file identifier."""
    item = await VoiceFile.filter(id=file_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="file not found")

    path = Path(item.file_url)
    if not path.exists():
        raise HTTPException(status_code=404, detail="physical file not found")
    return FileResponse(path=path, filename=item.file_name, media_type="application/octet-stream")


@router.post("/voice-tasks/{task_id}/export", response_model=ResponseModel)
async def export_task(task_id: int) -> ResponseModel:
    """Placeholder endpoint for exporting task outputs."""
    return ok({"task_id": task_id, "message": "TODO: export implementation"})


@router.post("/voice-tasks/{task_id}/import", response_model=ResponseModel)
async def import_task(task_id: int) -> ResponseModel:
    """Placeholder endpoint for importing task outputs."""
    return ok({"task_id": task_id, "message": "TODO: import implementation"})


@router.get("/voice-tasks/{task_id}/statistic", response_model=ResponseModel)
async def statistic_task(task_id: int) -> ResponseModel:
    """Return simple statistics for one task."""
    count = await VoiceFile.filter(task_id=task_id).count()
    return ok({"task_id": task_id, "file_count": count})


@router.get("/voice-tasks/{task_id}/analysis", response_model=ResponseModel)
async def analysis_task(task_id: int) -> ResponseModel:
    """Placeholder endpoint for task analysis results."""
    return ok({"task_id": task_id, "message": "TODO: analysis implementation"})


@router.get("/voice-tasks/{task_id}/show", response_model=ResponseModel)
async def show_task(task_id: int) -> ResponseModel:
    """Return lightweight task view for display scenarios."""
    task_obj = await VoiceTask.filter(id=task_id).first()
    task = (
        {
            "id": task_obj.id,
            "task_no": task_obj.task_no,
            "status": task_obj.status,
            "input_text": task_obj.input_text,
        }
        if task_obj
        else None
    )
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    return ok(task)


@router.post("/voice-tasks/{task_id}/edit", response_model=ResponseModel)
async def edit_task(task_id: int, payload: TextToSpeechRequest) -> ResponseModel:
    """Edit task input and style before processing is complete."""
    task = await VoiceTask.filter(id=task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    if task.status == TaskStatus.RUNNING:
        raise HTTPException(status_code=400, detail="running task cannot edit")

    style = await VoiceStyle.filter(code=payload.style_code, is_enabled=True).first()
    if not style:
        raise HTTPException(status_code=400, detail="voice style not found or disabled")

    task.input_text = payload.text
    task.style = style
    task.batch_size = payload.batch_size
    task.output_format = payload.format
    await task.save(update_fields=["input_text", "style_id", "batch_size", "output_format", "updated_at"])
    return ok({"task_id": task.id, "edited": True})
