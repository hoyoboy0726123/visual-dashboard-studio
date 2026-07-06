"""資料庫連線與初始化（SQLAlchemy 2.x）。

- `engine` / `SessionLocal`：連線與 session 工廠。
- `init_db()`：建立所有資料表（供 main.py 啟動時呼叫）。
- `get_session()`：FastAPI 依賴，逐請求取得/關閉 session。
- SQLite 需開啟 PRAGMA foreign_keys 才能讓 ON DELETE CASCADE 生效。
"""
from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """所有 ORM 模型的宣告基底。"""


_is_sqlite = settings.database_url.startswith("sqlite")
_connect_args = {"check_same_thread": False} if _is_sqlite else {}

engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


if _is_sqlite:

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record) -> None:  # noqa: ANN001
        """SQLite 預設不強制外鍵；開啟以支援 ON DELETE CASCADE。"""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def init_db() -> None:
    """建立所有資料表。匯入 models 以確保模型已註冊到 Base.metadata。"""
    from app import models  # noqa: F401  觸發模型註冊

    Base.metadata.create_all(bind=engine)


def get_session() -> Iterator[Session]:
    """FastAPI 依賴：提供 DB session 並確保關閉。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
