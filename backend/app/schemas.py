"""Pydantic 請求/回應模型（對應 SDD §5.2）。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# --- 共用 ---
class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Dashboard ---
class DashboardCreate(BaseModel):
    name: str = "My Dashboard"


class LayoutUpdate(BaseModel):
    layout_json: str = Field(description="react-grid-layout 版面 JSON 字串")


class BlockOut(ORMModel):
    id: str
    dashboard_id: str
    title: str
    status: str
    position_json: str
    created_at: datetime


class DashboardOut(ORMModel):
    id: str
    name: str
    layout_json: str
    created_at: datetime
    updated_at: datetime
    blocks: list[BlockOut] = []


# --- Block ---
class BlockCreate(BaseModel):
    dashboard_id: str
    title: str = "未命名區塊"


class BlockUpdate(BaseModel):
    title: str | None = None
    position_json: str | None = None
    status: str | None = None


# --- BlockFile ---
class BlockFileOut(ORMModel):
    id: str
    block_id: str
    filename: str
    filetype: str
    size_bytes: int
    parse_status: str
    parse_error: str | None = None
    created_at: datetime


# --- ChatMessage ---
class ChatRequest(BaseModel):
    message: str


class ChatMessageOut(ORMModel):
    id: str
    block_id: str
    role: str
    content: str
    created_at: datetime


# --- ChartSpec ---
class ChartSpecOut(ORMModel):
    id: str
    block_id: str
    version: int
    chart_type: str
    option_json: str
    title: str | None = None
    is_active: int
    created_at: datetime


class BlockDetailOut(BlockOut):
    files: list[BlockFileOut] = []
    messages: list[ChatMessageOut] = []
    active_chart: ChartSpecOut | None = None


# --- 檔案上傳 / 範例 ---
class FileUploadResponse(BaseModel):
    block_id: str
    files: list[BlockFileOut]
    block_status: str


class SampleOut(BaseModel):
    id: str
    filename: str


# --- 設定 (API 金鑰) ---
class SettingsOut(BaseModel):
    google_api_key_set: bool
    google_api_key_masked: str
    llm_model: str


class SettingsUpdate(BaseModel):
    google_api_key: str | None = None
    llm_model: str | None = None


class SettingsTestRequest(BaseModel):
    google_api_key: str | None = None  # 省略則測試目前已儲存的金鑰
    llm_model: str | None = None


class SettingsTestResult(BaseModel):
    ok: bool
    detail: str


# --- 通用回應 ---
class StatusResponse(BaseModel):
    status: str = "success"
    detail: str | None = None
