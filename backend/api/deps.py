from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from models.db import AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
