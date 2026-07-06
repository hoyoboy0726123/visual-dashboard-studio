"""上傳服務（對應 SDD §4.1、§6.3）。

- 格式白名單、大小上限驗證。
- 以 UUID 重新命名落地 storage/，避免路徑穿越。
"""
import os
import uuid
from pathlib import Path

from app.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".xlsx", ".xls", ".docx", ".csv", ".txt"}

# backend/storage
DEFAULT_STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage"


class UploadError(Exception):
    """上傳相關錯誤基底。"""


class UnsupportedFileType(UploadError):
    """副檔名不在白名單。"""


class FileTooLarge(UploadError):
    """超過大小上限。"""


def file_ext(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def validate(filename: str, size_bytes: int, *, max_bytes: int | None = None) -> str:
    """驗證副檔名與大小；通過回傳小寫副檔名，否則丟出對應例外。"""
    ext = file_ext(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise UnsupportedFileType(
            f"此格式暫不支援：{ext or '(無副檔名)'}，請用 PDF/Excel/Word/CSV/TXT"
        )
    limit = max_bytes if max_bytes is not None else settings.max_upload_bytes
    if size_bytes > limit:
        raise FileTooLarge(f"檔案超過上限（{limit} bytes）")
    return ext


def save_upload(
    content: bytes,
    filename: str,
    *,
    storage_dir: Path | str | None = None,
    max_bytes: int | None = None,
) -> dict:
    """驗證後把 bytes 以 UUID 檔名落地，回傳可寫入 BlockFile 的欄位 dict。"""
    ext = validate(filename, len(content), max_bytes=max_bytes)
    target_dir = Path(storage_dir) if storage_dir is not None else DEFAULT_STORAGE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    storage_path = target_dir / stored_name
    storage_path.write_bytes(content)
    return {
        "filename": filename,
        "filetype": ext,
        "size_bytes": len(content),
        "storage_path": str(storage_path),
    }
