"""API route dependencies."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db

get_db_session = get_db
