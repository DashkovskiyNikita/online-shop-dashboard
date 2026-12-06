import os
import logging
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import asyncpg

# Настройка логгера
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

load_dotenv()

DATABASE_URL = (
    f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)

pool: asyncpg.Pool | None = None


async def init_db() -> None:
    """Инициализация пула соединений с PostgreSQL."""
    global pool
    try:
        pool = await asyncpg.create_pool(
            dsn=DATABASE_URL,
            min_size=2,
            max_size=10,
            command_timeout=30,
        )
        logger.info("PostgreSQL connection pool initialized")
    except Exception as e:
        logger.error("Failed to initialize PostgreSQL pool: %s", e)
        raise


async def close_db() -> None:
    """Закрытие пула соединений."""
    global pool
    if pool is not None:
        await pool.close()
        logger.info("PostgreSQL connection pool closed")
        pool = None


@asynccontextmanager
async def get_conn():
    """Контекстный менеджер для получения соединения из пула."""
    if pool is None:
        raise RuntimeError("Database pool is not initialized. Call init_db() first.")
    async with pool.acquire() as conn:
        yield conn
