from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import close_db, init_db
from app.models import VoiceStyle
from app.routers.tts import router as tts_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage application startup/shutdown lifecycle resources."""
    await init_db()
    if not await VoiceStyle.exists():
        await VoiceStyle.create(code="female_soft_01", name="Female Soft 01", description="default")
        await VoiceStyle.create(code="male_news_01", name="Male News 01", description="default")
    yield
    await close_db()


app = FastAPI(title="TTS Service", version="0.1.0", lifespan=lifespan)
app.include_router(tts_router)


@app.get("/health")
async def health() -> dict:
    """Return a basic liveness probe response."""
    return {"status": "ok"}
