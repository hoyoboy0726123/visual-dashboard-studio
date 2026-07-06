"""ORM 模型（對應 SDD §3.3 五張資料表）。

關聯：Dashboard 1─* Block 1─*(BlockFile / ChatMessage / ChartSpec)
所有子表以外鍵 + ON DELETE CASCADE 級聯，並建立 SDD §3.3 索引。
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Dashboard(Base):
    __tablename__ = "dashboards"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False, default="My Dashboard")
    layout_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=_now, onupdate=_now
    )

    blocks: Mapped[list["Block"]] = relationship(
        back_populates="dashboard", cascade="all, delete-orphan"
    )


class Block(Base):
    __tablename__ = "blocks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    dashboard_id: Mapped[str] = mapped_column(
        ForeignKey("dashboards.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String, nullable=False, default="未命名區塊")
    # 狀態機：empty / parsing / ready / charting / done / error
    status: Mapped[str] = mapped_column(String, nullable=False, default="empty")
    position_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    dashboard: Mapped["Dashboard"] = relationship(back_populates="blocks")
    files: Mapped[list["BlockFile"]] = relationship(
        back_populates="block", cascade="all, delete-orphan"
    )
    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="block", cascade="all, delete-orphan"
    )
    charts: Mapped[list["ChartSpec"]] = relationship(
        back_populates="block", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("idx_blocks_dashboard", "dashboard_id"),)


class BlockFile(Base):
    __tablename__ = "block_files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    block_id: Mapped[str] = mapped_column(
        ForeignKey("blocks.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String, nullable=False)
    filetype: Mapped[str] = mapped_column(String, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    storage_path: Mapped[str] = mapped_column(String, nullable=False)
    markdown_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    # pending / success / failed
    parse_status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    block: Mapped["Block"] = relationship(back_populates="files")

    __table_args__ = (Index("idx_files_block", "block_id"),)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    block_id: Mapped[str] = mapped_column(
        ForeignKey("blocks.id", ondelete="CASCADE"), nullable=False
    )
    # user / assistant / system
    role: Mapped[str] = mapped_column(String, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    block: Mapped["Block"] = relationship(back_populates="messages")

    __table_args__ = (Index("idx_messages_block", "block_id"),)


class ChartSpec(Base):
    __tablename__ = "chart_specs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    block_id: Mapped[str] = mapped_column(
        ForeignKey("blocks.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    # bar/line/pie/area/scatter/radar/boxplot/heatmap/kpi/gauge/table
    chart_type: Mapped[str] = mapped_column(String, nullable=False)
    option_json: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    block: Mapped["Block"] = relationship(back_populates="charts")

    __table_args__ = (Index("idx_specs_block", "block_id"),)
