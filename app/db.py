from tortoise import Tortoise

from app.config import settings


TORTOISE_ORM = {
    "connections": {"default": settings.db_url},
    "apps": {
        "models": {
            "models": ["app.models"],
            "default_connection": "default",
        }
    },
}


async def init_db() -> None:
    """Initialize Tortoise ORM and auto-create schemas."""
    await Tortoise.init(config=TORTOISE_ORM)
    await Tortoise.generate_schemas()


async def close_db() -> None:
    """Close all active database connections."""
    await Tortoise.close_connections()
