from pathlib import Path

from sqlalchemy import MetaData, event, inspect, text
from sqlalchemy.engine import Connection, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "%(column_0_label)s_idx",
    "uq": "%(table_name)s_%(column_0_name)s_key",
    "ck": "%(table_name)s_%(constraint_name)s_check",
    "fk": "%(table_name)s_%(column_0_name)s_fkey",
    "pk": "%(table_name)s_pkey",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def create_engine(database_url: str) -> AsyncEngine:
    url = make_url(database_url)
    if url.get_backend_name() == "sqlite" and url.database and url.database != ":memory:":
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    engine = create_async_engine(database_url)
    if url.get_backend_name() == "sqlite":

        @event.listens_for(engine.sync_engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record) -> None:
            # SQLite leaves FK enforcement off per connection, so ON DELETE
            # CASCADE would be a no-op without this.
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker:
    return async_sessionmaker(engine, expire_on_commit=False)


def add_item_updated_at_if_missing(sync_conn: Connection) -> None:
    """Add item.updated_at to a database created before the column existed.

    create_all only creates missing tables, never columns, until Alembic lands.
    Existing rows start out as last edited when they were created.
    """
    inspector = inspect(sync_conn)
    if "item" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("item")}
    if "updated_at" in columns:
        return
    sync_conn.execute(text("ALTER TABLE item ADD COLUMN updated_at DATETIME"))
    sync_conn.execute(text("UPDATE item SET updated_at = created_at"))
