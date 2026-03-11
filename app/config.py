from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    db_url: str = "mysql://root:password@127.0.0.1:3306/tts"
    redis_url: str = "redis://127.0.0.1:6379/0"
    redis_task_queue: str = "tts:tasks"
    audio_dir: str = "storage/audio"
    tts_engine: str = "qwen"
    qwen_model_name: str = "Qwen/Qwen3-TTS-1.7B"
    qwen_device: str = "cpu"
    qwen_fallback_to_mock: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
