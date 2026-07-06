"""upload_service 單元測試（TASK-004，純邏輯）。"""
import os

import pytest

from app.services import upload_service as us


def test_extension_whitelist():
    assert us.validate("ok.xlsx", 10) == ".xlsx"
    assert us.validate("報告.PDF", 10) == ".pdf"  # 大小寫不敏感
    with pytest.raises(us.UnsupportedFileType):
        us.validate("bad.exe", 10)
    with pytest.raises(us.UnsupportedFileType):
        us.validate("noext", 10)


def test_size_limit():
    assert us.validate("ok.pdf", 50, max_bytes=50) == ".pdf"  # 等於上限可通過
    with pytest.raises(us.FileTooLarge):
        us.validate("ok.pdf", 51, max_bytes=50)


def test_save_upload_roundtrip(tmp_path):
    rec = us.save_upload(b"hello world", "季報.txt", storage_dir=tmp_path)
    assert rec["size_bytes"] == 11
    assert rec["filetype"] == ".txt"
    assert rec["filename"] == "季報.txt"
    stored = tmp_path / os.path.basename(rec["storage_path"])
    assert stored.exists()
    assert stored.read_bytes() == b"hello world"
    # 落地檔名為 UUID，不含原始檔名（避免路徑穿越）
    assert "季報" not in os.path.basename(rec["storage_path"])


def test_save_upload_rejects_bad_type(tmp_path):
    with pytest.raises(us.UnsupportedFileType):
        us.save_upload(b"x", "malware.exe", storage_dir=tmp_path)
