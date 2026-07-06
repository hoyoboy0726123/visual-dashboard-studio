"""FastAPI 進入點。

建立 app、CORS、啟動時 init_db、掛載路由、健康檢查。
對話 SSE 路由（chat）於 TASK-008 掛載。
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.routers import blocks, chat, dashboards, files, samples, settings as settings_router
from app.runtime import FRONTEND_DIR


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Executive Dashboard Studio API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboards.router)
app.include_router(blocks.router)
app.include_router(files.router)
app.include_router(samples.router)
app.include_router(chat.router)
app.include_router(settings_router.router)


@app.get("/api/health")
def health() -> dict:
    """健康檢查：確認 app 起得來、目前使用的模型名稱。"""
    return {"status": "ok", "model": settings.llm_model}


# 若前端已建置（打包後或本機 build），由後端直接提供 SPA 靜態檔，
# 使單一服務即可同時服務 API 與前端（exe 模式用）。開發模式無 dist 時略過，仍走 Vite。
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
