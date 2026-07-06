"""執行環境路徑：同時支援開發模式與 PyInstaller 打包後的 exe。

- 可寫入檔案（.env / app.db / storage）放在「exe 旁」(frozen) 或 backend/ (dev)。
- 打包唯讀資源（前端靜態檔 / 範例檔）放在 PyInstaller 的 _MEIPASS (frozen)。
"""
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)

if FROZEN:
    # 打包後：可寫資料放 exe 所在資料夾；唯讀資源在解壓目錄 _MEIPASS
    RUNTIME_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", RUNTIME_DIR))
else:
    # 開發模式：backend/ 目錄
    RUNTIME_DIR = Path(__file__).resolve().parents[1]
    BUNDLE_DIR = RUNTIME_DIR

ENV_PATH = RUNTIME_DIR / ".env"
DB_PATH = RUNTIME_DIR / "app.db"
STORAGE_DIR = RUNTIME_DIR / "storage"
SAMPLES_DIR = (BUNDLE_DIR / "samples") if FROZEN else (RUNTIME_DIR / "samples")
FRONTEND_DIR = BUNDLE_DIR / "frontend_dist"
