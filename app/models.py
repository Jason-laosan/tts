from tortoise import fields
from tortoise.models import Model

from app.enums import TaskStatus


class User(Model):
    id = fields.BigIntField(pk=True)
    username = fields.CharField(max_length=64, unique=True)
    email = fields.CharField(max_length=128, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "user"


class VoiceStyle(Model):
    id = fields.BigIntField(pk=True)
    code = fields.CharField(max_length=64, unique=True)
    name = fields.CharField(max_length=64)
    description = fields.CharField(max_length=255, null=True)
    is_enabled = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "voice_style"


class VoiceTask(Model):
    id = fields.BigIntField(pk=True)
    task_no = fields.CharField(max_length=64, unique=True)
    user = fields.ForeignKeyField("models.User", related_name="tasks", null=True)
    style = fields.ForeignKeyField("models.VoiceStyle", related_name="tasks")
    input_text = fields.TextField()
    batch_size = fields.IntField(default=1)
    output_format = fields.CharField(max_length=16, default="wav")
    status = fields.CharEnumField(TaskStatus, max_length=16, default=TaskStatus.PENDING, index=True)
    priority = fields.IntField(default=5)
    error_message = fields.CharField(max_length=500, null=True)
    retry_count = fields.IntField(default=0)
    started_at = fields.DatetimeField(null=True)
    finished_at = fields.DatetimeField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "voice_task"


class VoiceFile(Model):
    id = fields.BigIntField(pk=True)
    task = fields.ForeignKeyField("models.VoiceTask", related_name="files")
    file_name = fields.CharField(max_length=255)
    file_url = fields.CharField(max_length=500)
    file_size = fields.BigIntField(default=0)
    duration_ms = fields.IntField(default=0)
    format = fields.CharField(max_length=16)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "voice_file"
