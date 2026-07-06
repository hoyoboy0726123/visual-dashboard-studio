"""設定路由：讓前端讀取/更新 API 金鑰與模型，並測試連線。

更新會寫入 backend/.env 並即時套用到執行中的 settings（get_agent 於每次請求
讀取 settings.google_api_key，故無需重啟即生效）。
"""
from pathlib import Path

from fastapi import APIRouter

from app import schemas
from app.config import settings
from app.services.llm_client import test_api_key

router = APIRouter(prefix="/api/settings", tags=["settings"])

# backend/.env
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
_PLACEHOLDER = "your-google-api-key-here"


def _is_set(key: str) -> bool:
    return bool(key) and key != _PLACEHOLDER


def _mask(key: str) -> str:
    if not _is_set(key):
        return ""
    return key[:4] + "••••" + key[-4:] if len(key) > 8 else "••••"


def _write_env(updates: dict[str, str]) -> None:
    """更新（或新增）.env 中的指定鍵，保留其餘行與註解。"""
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    remaining = dict(updates)
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in remaining:
                out.append(f"{key}={remaining.pop(key)}")
                continue
        out.append(line)
    for key, value in remaining.items():
        out.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(out) + "\n", encoding="utf-8")


def _current() -> schemas.SettingsOut:
    return schemas.SettingsOut(
        google_api_key_set=_is_set(settings.google_api_key),
        google_api_key_masked=_mask(settings.google_api_key),
        llm_model=settings.llm_model,
    )


@router.get("", response_model=schemas.SettingsOut)
def get_settings():
    return _current()


@router.put("", response_model=schemas.SettingsOut)
def update_settings(body: schemas.SettingsUpdate):
    updates: dict[str, str] = {}
    if body.google_api_key is not None and body.google_api_key.strip():
        settings.google_api_key = body.google_api_key.strip()
        updates["GOOGLE_API_KEY"] = settings.google_api_key
    if body.llm_model is not None and body.llm_model.strip():
        settings.llm_model = body.llm_model.strip()
        updates["LLM_MODEL"] = settings.llm_model
    if updates:
        _write_env(updates)
    return _current()


@router.post("/test", response_model=schemas.SettingsTestResult)
def test_settings(body: schemas.SettingsTestRequest):
    key = (body.google_api_key or "").strip() or settings.google_api_key
    model = (body.llm_model or "").strip() or settings.llm_model
    ok, detail = test_api_key(key, model)
    return schemas.SettingsTestResult(ok=ok, detail=detail)
