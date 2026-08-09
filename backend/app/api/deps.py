"""API route dependencies."""

from app.database import get_db

get_db_session = get_db
