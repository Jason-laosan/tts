import asyncio
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from app.db import close_db, init_db
from app.enums import TaskStatus
from app.models import VoiceFile, VoiceTask
from app.services.queue import dequeue_task
from app.services.tts_engine import synthesize


async def process_task(task_id: int) -> None:
    """Consume and process one task, then persist output and status."""
    task = await VoiceTask.filter(id=task_id).select_related("style").first()
    if not task:
        return
    if task.status in [TaskStatus.CANCELED, TaskStatus.SUCCESS]:
        return

    task.status = TaskStatus.RUNNING
    task.started_at = datetime.utcnow()
    task.error_message = None
    await task.save(update_fields=["status", "started_at", "error_message", "updated_at"])

    try:
        suffix = (task.output_format or "wav").lower()
        file_name = f"{task.task_no}-{uuid4().hex[:8]}.{suffix}"
        file_url, file_size, duration_ms = await synthesize(
            text=task.input_text,
            style_code=task.style.code,
            file_name=file_name,
            fmt=suffix,
        )

        await VoiceFile.create(
            task=task,
            file_name=file_name,
            file_url=file_url,
            file_size=file_size,
            duration_ms=duration_ms,
            format=suffix,
        )
        task.status = TaskStatus.SUCCESS
        task.finished_at = datetime.utcnow()
        await task.save(update_fields=["status", "finished_at", "updated_at"])
    except Exception as exc:
        task.status = TaskStatus.FAILED
        task.error_message = str(exc)[:500]
        task.finished_at = datetime.utcnow()
        await task.save(update_fields=["status", "error_message", "finished_at", "updated_at"])


async def run_worker() -> None:
    """Run the worker loop and continuously handle queued tasks."""
    await init_db()
    Path("storage/audio").mkdir(parents=True, exist_ok=True)
    try:
        while True:
            payload = await dequeue_task(timeout_seconds=5)
            if not payload:
                await asyncio.sleep(0.2)
                continue
            task_id = payload.get("task_id")
            if task_id is None:
                continue
            await process_task(task_id)
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(run_worker())
