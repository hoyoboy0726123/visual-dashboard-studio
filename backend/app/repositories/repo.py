"""資料存取層（對應 SDD §4.6）。

區塊隔離的資料閘門：所有子資源查詢一律以 block_id / dashboard_id 過濾，
資料層即保證不跨區塊外洩。
"""
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app import models


# ---------------- Dashboard ----------------
def create_dashboard(session: Session, name: str = "My Dashboard") -> models.Dashboard:
    d = models.Dashboard(name=name)
    session.add(d)
    session.commit()
    session.refresh(d)
    return d


def get_dashboard(session: Session, dashboard_id: str) -> models.Dashboard | None:
    return session.get(models.Dashboard, dashboard_id)


def update_layout(session: Session, dashboard_id: str, layout_json: str) -> models.Dashboard | None:
    d = session.get(models.Dashboard, dashboard_id)
    if d is None:
        return None
    d.layout_json = layout_json
    session.commit()
    session.refresh(d)
    return d


# ---------------- Block ----------------
def create_block(session: Session, dashboard_id: str, title: str = "未命名區塊") -> models.Block:
    b = models.Block(dashboard_id=dashboard_id, title=title)
    session.add(b)
    session.commit()
    session.refresh(b)
    return b


def get_block(session: Session, block_id: str) -> models.Block | None:
    return session.get(models.Block, block_id)


def list_blocks(session: Session, dashboard_id: str) -> list[models.Block]:
    stmt = select(models.Block).where(models.Block.dashboard_id == dashboard_id)
    return list(session.scalars(stmt))


def update_block(
    session: Session,
    block_id: str,
    *,
    title: str | None = None,
    position_json: str | None = None,
    status: str | None = None,
) -> models.Block | None:
    b = session.get(models.Block, block_id)
    if b is None:
        return None
    if title is not None:
        b.title = title
    if position_json is not None:
        b.position_json = position_json
    if status is not None:
        b.status = status
    session.commit()
    session.refresh(b)
    return b


def delete_block(session: Session, block_id: str) -> bool:
    b = session.get(models.Block, block_id)
    if b is None:
        return False
    session.delete(b)  # 子表由 ORM cascade 級聯刪除
    session.commit()
    return True


# ---------------- BlockFile ----------------
def add_file(
    session: Session,
    block_id: str,
    *,
    filename: str,
    filetype: str,
    storage_path: str,
    size_bytes: int = 0,
) -> models.BlockFile:
    f = models.BlockFile(
        block_id=block_id,
        filename=filename,
        filetype=filetype,
        storage_path=storage_path,
        size_bytes=size_bytes,
    )
    session.add(f)
    session.commit()
    session.refresh(f)
    return f


def get_block_files(session: Session, block_id: str) -> list[models.BlockFile]:
    """取該區塊全部檔案（區塊隔離查詢）。"""
    stmt = select(models.BlockFile).where(models.BlockFile.block_id == block_id)
    return list(session.scalars(stmt))


def update_file_parse(
    session: Session,
    file_id: str,
    *,
    markdown_content: str | None = None,
    parse_status: str,
    parse_error: str | None = None,
) -> models.BlockFile | None:
    f = session.get(models.BlockFile, file_id)
    if f is None:
        return None
    f.markdown_content = markdown_content
    f.parse_status = parse_status
    f.parse_error = parse_error
    session.commit()
    session.refresh(f)
    return f


# ---------------- ChatMessage ----------------
def add_message(session: Session, block_id: str, role: str, content: str) -> models.ChatMessage:
    m = models.ChatMessage(block_id=block_id, role=role, content=content)
    session.add(m)
    session.commit()
    session.refresh(m)
    return m


def get_messages(session: Session, block_id: str) -> list[models.ChatMessage]:
    """取該區塊對話歷史（插入順序，區塊隔離查詢）。

    以 created_at 為主、SQLite rowid 為次要排序：即使同一毫秒內建立多筆
    （created_at 相同），rowid 單調遞增仍保證回傳為插入順序（MVP 為 SQLite）。
    """
    stmt = (
        select(models.ChatMessage)
        .where(models.ChatMessage.block_id == block_id)
        .order_by(models.ChatMessage.created_at, text("chat_messages.rowid"))
    )
    return list(session.scalars(stmt))


# ---------------- ChartSpec ----------------
def add_chart(
    session: Session,
    block_id: str,
    *,
    chart_type: str,
    option_json: str,
    title: str | None = None,
) -> models.ChartSpec:
    """新增圖表規格：把該區塊既有 active 版本設為 0，版本號 +1，新版設為 active。"""
    existing = list(
        session.scalars(select(models.ChartSpec).where(models.ChartSpec.block_id == block_id))
    )
    for spec in existing:
        spec.is_active = 0
    next_version = max((s.version for s in existing), default=0) + 1
    c = models.ChartSpec(
        block_id=block_id,
        chart_type=chart_type,
        option_json=option_json,
        title=title,
        version=next_version,
        is_active=1,
    )
    session.add(c)
    session.commit()
    session.refresh(c)
    return c


def get_active_chart(session: Session, block_id: str) -> models.ChartSpec | None:
    """取該區塊目前顯示的圖表規格（is_active=1）。"""
    stmt = (
        select(models.ChartSpec)
        .where(models.ChartSpec.block_id == block_id, models.ChartSpec.is_active == 1)
        .order_by(models.ChartSpec.version.desc())
    )
    return session.scalars(stmt).first()
