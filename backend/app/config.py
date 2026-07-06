"""應用設定：由環境變數 / .env 載入（見 .env.example）。"""
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.runtime import DB_PATH, ENV_PATH


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ENV_PATH), extra="ignore")

    # Google Generative AI (Gemma)
    google_api_key: str = ""
    llm_model: str = "gemma-4-31b-it"

    # LLM 送出頻率管控（全域 token bucket，避免觸發免費層速率限制）
    # 每分鐘最多幾次 LLM 呼叫（<=0 表示不限制）；burst 為可瞬間累積的請求數
    llm_max_rpm: int = 10
    llm_burst: int = 3
    # 暫時性錯誤（5xx/429/網路）最多重試次數（指數退避）
    llm_max_retries: int = 3

    # 資料庫（預設放在執行目錄，打包後即 exe 旁）
    database_url: str = f"sqlite:///{DB_PATH.as_posix()}"

    # 上傳限制
    max_upload_mb: int = 20

    # CORS 允許來源（逗號分隔字串）
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        """把逗號分隔的 CORS_ORIGINS 拆成清單。"""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


settings = Settings()
