# 主管班動態儀表板框架 — 軟體設計文件 (SDD)

## 文件資訊

| 項目 | 內容 |
|------|------|
| 專案名稱 | Executive Dashboard Studio（主管班動態儀表板框架） |
| 文件版本 | 1.1 |
| 建立日期 | 2026年7月3日 |
| 最後更新 | 2026年7月3日 |
| 對應 PRD 版本 | 1.1 |
| 文件狀態 | 設計中 |

---

## 1. 簡介

### 1.1 文件目的
本 SDD 依據 `PRD.md`（v1.1）撰寫，目標讀者為 **AI Coding Agent（如 Claude Code、Cursor、Codex）** 與開發人員。內容以「可依序讀取、逐步生成程式碼」為原則，明確定義技術架構、資料模型、模組介面、API 規格與實作路徑，讓 AI Agent 能據此直接開發出可運行的演示系統。

### 1.2 專案概述
- **專案目標**：打造一個區塊化（block-based）、可自由組合的動態儀表板。使用者拖入 PDF/Excel/Word 等文件，經 microsoft/markitdown 轉為 Markdown 後，由每個區塊內獨立的 AI Agent（真實串接 Google Gemma，透過 google-genai）以對話方式協助釐清需求並生成/修改動態圖表。
- **核心功能摘要**：區塊管理、寬容檔案輸入、markitdown 解析、區塊內獨立 AI 諮詢、動態圖表生成與迭代、範例素材、展示/匯出。
- **預期使用者**：企業中高階主管（主要）、課程講師與企業幕僚（次要）。

### 1.3 系統範圍
- **系統邊界**：單機/單人的 Web 應用，前端 React SPA + 後端 FastAPI 服務，本機執行；LLM 能力透過後端代理呼叫 Google Generative AI API（Gemma）。
- **包含的功能**：PRD §4.1–4.8 全部 MVP 功能。
- **不包含的功能**：多人帳號/權限、雲端永久儲存、即時資料源串接、排程推送、協作編輯、PDF/PPT 完整報告匯出、Docker/K8s/CI-CD（本 SDD 依架構師預設排除容器化與雲端部署章節）。

### 1.4 術語與縮寫

| 術語 | 定義 |
|------|------|
| Block（區塊） | 儀表板畫布上的最小組成單位，內含檔案、對話與圖表，彼此獨立 |
| Agent（區塊 AI 助理） | 綁定於單一區塊、僅掌管該區塊檔案的對話式 AI，透過 Google Gemma（google-genai）實作 |
| markitdown | Microsoft 開源套件，將 Office/PDF 等文件轉為 Markdown |
| Chart Spec | AI 產出的結構化圖表規格（JSON），前端據此以 ECharts 渲染 |
| Dashboard | 一組區塊與其版面的集合 |
| SPA | 單頁應用（Single Page Application） |
| SSE | Server-Sent Events，用於串流 AI 回應 |

---

## 2. 技術架構

### 2.1 技術選型總覽

| 層級 | 技術選擇 | 版本 | 選用理由 |
|------|----------|------|----------|
| 程式語言（前端） | TypeScript | 5.x | 型別安全、與 React 生態整合佳 |
| 程式語言（後端） | Python | 3.11+ | markitdown 原生 Python；FastAPI 生態成熟 |
| 前端框架 | React | 18.x | 元件化、生態成熟，適合區塊化 UI |
| 建置工具 | Vite | 5.x | 快速啟動與熱更新，演示體驗佳 |
| 狀態管理 | Zustand | 4.x | 輕量、易上手，適合區塊獨立狀態 |
| 版面/拖放 | react-grid-layout + dnd-kit | 1.x / 6.x | 可拖拉縮放的區塊畫布、檔案拖放 |
| 圖表引擎 | Apache ECharts (echarts-for-react) | 5.x | 一次涵蓋基礎圖、進階統計圖、KPI/儀表、熱力圖等 |
| 後端框架 | FastAPI | 0.11x | 非同步、內建 OpenAPI、SSE 串流支援佳 |
| ASGI 伺服器 | Uvicorn | 0.3x | FastAPI 標準搭配 |
| 文件解析 | markitdown | 最新穩定版 | PRD 指定，統一轉 Markdown |
| AI 能力 | Google Gemma（`gemma-4-31b-it`），透過 Google Generative AI API | Generative Language API | PRD 指定真實串接 LLM |
| Google GenAI SDK | `google-genai`（Python，`from google import genai`） | 最新穩定版 | 官方 SDK，支援串流生成與 function calling；以 `GOOGLE_API_KEY` 驗證 |
| 資料庫 | SQLite | 3.x | 單檔、免安裝伺服器，適合單機演示 |
| ORM | SQLAlchemy | 2.x | 成熟、可平滑升級 PostgreSQL |
| 資料驗證 | Pydantic | 2.x | FastAPI 原生整合，定義請求/回應模型 |

### 2.2 系統架構圖

```
┌───────────────────────────────────────────────────────────────────┐
│                          用戶端 (Browser)                           │
└───────────────────────────────────────────────────────────────────┘
                                  │  HTTP / SSE
                                  ▼
┌───────────────────────────────────────────────────────────────────┐
│                  前端應用 Frontend (React + Vite)                    │
│  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐            │
│  │ DashboardCanvas│ │  Block 元件    │ │ 展示/匯出模式  │            │
│  │ (區塊自由排版)  │ │ ┌───────────┐ │ │               │            │
│  └───────────────┘ │ │FileDropzone│ │ └───────────────┘            │
│                     │ │ ChatPanel  │ │  狀態管理: Zustand           │
│                     │ │ ChartView  │ │  API Client (fetch/SSE)      │
│                     │ └───────────┘ │                              │
│                     └───────────────┘                              │
└───────────────────────────────────────────────────────────────────┘
                                  │  REST /api/* + SSE
                                  ▼
┌───────────────────────────────────────────────────────────────────┐
│                    後端服務 Backend (FastAPI)                        │
│  ┌────────────┐ ┌────────────┐ ┌───────────────┐ ┌──────────────┐ │
│  │ 區塊 API    │ │ 檔案上傳    │ │ 解析服務       │ │ 對話/Agent   │ │
│  │ routers/   │ │ 服務        │ │ (markitdown)  │ │ 編排服務      │ │
│  │ blocks.py  │ │ upload_svc │ │ parser_svc    │ │ agent_svc    │ │
│  └────────────┘ └────────────┘ └───────────────┘ └──────┬───────┘ │
│  ┌────────────┐ ┌────────────┐ ┌───────────────┐        │         │
│  │ 儀表板 API  │ │ 圖表規格    │ │ 持久化 (repo)  │        ▼         │
│  │ dashboards │ │ chart_svc  │ │ SQLAlchemy    │  ┌──────────────┐ │
│  └────────────┘ └────────────┘ └───────────────┘  │ LLM Client   │ │
│                                                    │ google-genai │ │
│                                                    └──────┬───────┘ │
└───────────────────────────────────────────────────────────┼───────┘
                                  │                          │
                                  ▼                          ▼
                    ┌──────────────────────┐    ┌──────────────────────┐
                    │   SQLite (app.db)     │    │  Google GenAI (Gemma) │
                    │  儀表板/區塊/檔案/     │    │   (外部服務)          │
                    │  對話/圖表規格         │    └──────────────────────┘
                    └──────────────────────┘
```

**區塊隔離原則（貫穿全系統）**：每個 Block 的檔案、Markdown、對話歷史、圖表規格皆以 `block_id` 綁定；Agent 呼叫 LLM 時，上下文只組裝該 `block_id` 之下的資料，**後端在組裝 prompt 時強制以 block_id 過濾**，確保區塊間互不污染。

### 2.3 目錄結構

```
exec-dashboard-studio/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI 進入點、CORS、路由掛載
│   │   ├── config.py               # 設定與環境變數 (Pydantic Settings)
│   │   ├── database.py             # SQLAlchemy engine/session、init_db
│   │   ├── models.py               # ORM 模型 (Dashboard/Block/BlockFile/ChatMessage/ChartSpec)
│   │   ├── schemas.py              # Pydantic 請求/回應模型
│   │   ├── routers/
│   │   │   ├── dashboards.py       # 儀表板 CRUD、版面
│   │   │   ├── blocks.py           # 區塊 CRUD
│   │   │   ├── files.py            # 檔案上傳與解析
│   │   │   ├── chat.py             # 區塊 AI 對話 (SSE 串流)
│   │   │   └── samples.py          # 範例素材列表與載入
│   │   ├── services/
│   │   │   ├── upload_service.py   # 檔案落地、驗證
│   │   │   ├── parser_service.py   # markitdown 轉 Markdown
│   │   │   ├── agent_service.py    # 區塊 Agent 編排、上下文隔離
│   │   │   ├── llm_client.py       # google-genai 封裝 (串流、function calling)
│   │   │   └── chart_service.py    # Chart Spec 驗證與正規化
│   │   └── repositories/
│   │       └── repo.py             # 資料存取層 (CRUD)
│   ├── samples/                    # 範例檔案 (營收.xlsx / 市場報告.pdf / 會議紀要.docx)
│   ├── storage/                    # 上傳檔案落地 (gitignore)
│   ├── requirements.txt
│   └── .env.example                # GOOGLE_API_KEY 等
├── frontend/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── store/                  # Zustand stores (dashboard, blocks)
│   │   ├── api/                    # API client、SSE 封裝
│   │   ├── components/
│   │   │   ├── DashboardCanvas.tsx # react-grid-layout 畫布
│   │   │   ├── Block.tsx           # 單一區塊容器 + 狀態機
│   │   │   ├── FileDropzone.tsx    # 拖放/選檔
│   │   │   ├── ChatPanel.tsx       # 區塊內對話
│   │   │   ├── ChartView.tsx       # ECharts 渲染
│   │   │   └── PresentMode.tsx     # 展示模式
│   │   ├── types/                  # TypeScript 型別 (含 ChartSpec)
│   │   └── styles/                 # 主題 (深/淺色)
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   └── diagrams/
│       ├── concept-architecture.puml / .svg
│       └── technical-architecture.puml / .svg
├── PRD.md
├── SDD.md
├── TASK.md
├── CHANGELOG.md
└── README.md
```

---

## 3. 資料設計

### 3.1 資料庫選型
- **選用資料庫**：SQLite（單一 `app.db` 檔）。
- **選用理由**：單機演示無需伺服器型資料庫，零安裝、易攜帶；透過 SQLAlchemy 抽象，未來可平滑切換 PostgreSQL。
- **連線方式**：SQLAlchemy `create_engine("sqlite:///app.db", connect_args={"check_same_thread": False})`，以 session 管理交易。

### 3.2 實體關係圖 (ER Diagram)

```
[Dashboard] 1 ──── * [Block]
                        │
                        ├── 1 ──── * [BlockFile]
                        ├── 1 ──── * [ChatMessage]
                        └── 1 ──── * [ChartSpec]
```

- 一個 Dashboard 含多個 Block。
- 一個 Block 含多個 BlockFile（支援單區塊多檔）、多筆 ChatMessage（對話歷史）、多筆 ChartSpec（版本化圖表規格）。
- 刪除 Block 時，其下 BlockFile / ChatMessage / ChartSpec 一併級聯刪除（`ON DELETE CASCADE`）。

### 3.3 資料表設計

**Table: dashboards**
| 欄位名稱 | 資料型態 | 允許 NULL | 預設值 | 說明 | 約束 |
|----------|----------|-----------|--------|------|------|
| id | TEXT(UUID) | NO | uuid4 | 主鍵 | PRIMARY KEY |
| name | TEXT | NO | 'My Dashboard' | 儀表板名稱 | |
| layout_json | TEXT | YES | '[]' | react-grid-layout 版面 JSON | |
| created_at | DATETIME | NO | now | 建立時間 | |
| updated_at | DATETIME | NO | now | 更新時間 | |

**Table: blocks**
| 欄位名稱 | 資料型態 | 允許 NULL | 預設值 | 說明 | 約束 |
|----------|----------|-----------|--------|------|------|
| id | TEXT(UUID) | NO | uuid4 | 主鍵 | PRIMARY KEY |
| dashboard_id | TEXT | NO | | 所屬儀表板 | FK → dashboards.id, CASCADE |
| title | TEXT | NO | '未命名區塊' | 區塊標題 | |
| status | TEXT | NO | 'empty' | 狀態機：empty/parsing/ready/charting/done/error | |
| position_json | TEXT | YES | '{}' | 座標與尺寸 {x,y,w,h} | |
| created_at | DATETIME | NO | now | 建立時間 | |

**Table: block_files**
| 欄位名稱 | 資料型態 | 允許 NULL | 預設值 | 說明 | 約束 |
|----------|----------|-----------|--------|------|------|
| id | TEXT(UUID) | NO | uuid4 | 主鍵 | PRIMARY KEY |
| block_id | TEXT | NO | | 所屬區塊 | FK → blocks.id, CASCADE |
| filename | TEXT | NO | | 原始檔名 | |
| filetype | TEXT | NO | | 副檔名/MIME | |
| size_bytes | INTEGER | NO | 0 | 檔案大小 | |
| storage_path | TEXT | NO | | 落地路徑 | |
| markdown_content | TEXT | YES | NULL | markitdown 轉換結果 | |
| parse_status | TEXT | NO | 'pending' | pending/success/failed | |
| parse_error | TEXT | YES | NULL | 失敗原因 | |
| created_at | DATETIME | NO | now | 建立時間 | |

**Table: chat_messages**
| 欄位名稱 | 資料型態 | 允許 NULL | 預設值 | 說明 | 約束 |
|----------|----------|-----------|--------|------|------|
| id | TEXT(UUID) | NO | uuid4 | 主鍵 | PRIMARY KEY |
| block_id | TEXT | NO | | 所屬區塊 | FK → blocks.id, CASCADE |
| role | TEXT | NO | | user/assistant/system | |
| content | TEXT | NO | | 訊息內容 | |
| created_at | DATETIME | NO | now | 建立時間 | |

**Table: chart_specs**
| 欄位名稱 | 資料型態 | 允許 NULL | 預設值 | 說明 | 約束 |
|----------|----------|-----------|--------|------|------|
| id | TEXT(UUID) | NO | uuid4 | 主鍵 | PRIMARY KEY |
| block_id | TEXT | NO | | 所屬區塊 | FK → blocks.id, CASCADE |
| version | INTEGER | NO | 1 | 版本（每次修改 +1） | |
| chart_type | TEXT | NO | | bar/line/pie/area/scatter/radar/boxplot/heatmap/treemap/kpi/gauge/table | |
| option_json | TEXT | NO | | ECharts option（或 KPI/table 規格）JSON | |
| title | TEXT | YES | NULL | 圖表標題 | |
| is_active | INTEGER | NO | 1 | 是否為目前顯示版本 | |
| created_at | DATETIME | NO | now | 建立時間 | |

**索引設計：**
| 索引名稱 | 欄位 | 類型 | 用途 |
|----------|------|------|------|
| idx_blocks_dashboard | blocks.dashboard_id | INDEX | 依儀表板查區塊 |
| idx_files_block | block_files.block_id | INDEX | 依區塊查檔案 |
| idx_messages_block | chat_messages.block_id | INDEX | 依區塊查對話（隔離查詢核心） |
| idx_specs_block | chart_specs.block_id | INDEX | 依區塊查圖表規格 |

### 3.4 資料關聯
- 所有子表以 `block_id` 外鍵參照 `blocks.id`，`blocks.dashboard_id` 參照 `dashboards.id`，皆設 `ON DELETE CASCADE`。
- **區塊隔離的資料基礎**：任何 Agent 上下文組裝、圖表查詢，一律以 `WHERE block_id = ?` 過濾，資料層即保證不跨區塊。

---

## 4. 模組設計

### 4.1 模組總覽

| 模組名稱 | 檔案路徑 | 職責 | 依賴模組 |
|----------|----------|------|----------|
| 應用進入點 | `backend/app/main.py` | 建立 FastAPI app、CORS、掛載路由、啟動時 init_db | routers, database |
| 資料庫 | `backend/app/database.py` | engine/session、init_db | models |
| ORM 模型 | `backend/app/models.py` | 5 張表的 ORM 定義 | database |
| 資料存取層 | `backend/app/repositories/repo.py` | 各實體 CRUD、以 block_id 過濾 | models |
| 上傳服務 | `backend/app/services/upload_service.py` | 檔案驗證、落地 storage/ | config |
| 解析服務 | `backend/app/services/parser_service.py` | 呼叫 markitdown 轉 Markdown | markitdown |
| LLM 客戶端 | `backend/app/services/llm_client.py` | 封裝 google-genai 生成、串流 | google-genai SDK, config |
| Agent 編排 | `backend/app/services/agent_service.py` | 組裝區塊上下文、提示詞、解析工具呼叫 | llm_client, repo, chart_service |
| 圖表服務 | `backend/app/services/chart_service.py` | 驗證/正規化 Chart Spec | schemas |
| 區塊路由 | `backend/app/routers/blocks.py` | 區塊 CRUD API | repo |
| 檔案路由 | `backend/app/routers/files.py` | 上傳 + 觸發解析 API | upload_service, parser_service, repo |
| 對話路由 | `backend/app/routers/chat.py` | 區塊對話 SSE API | agent_service, repo |
| 儀表板路由 | `backend/app/routers/dashboards.py` | 儀表板 CRUD、版面 API | repo |
| 範例路由 | `backend/app/routers/samples.py` | 範例檔列表與載入 | upload_service, repo |
| 前端畫布 | `frontend/src/components/DashboardCanvas.tsx` | 區塊排版、新增區塊 | store, Block |
| 前端區塊 | `frontend/src/components/Block.tsx` | 區塊狀態機、串接子元件 | api, ChatPanel, ChartView, FileDropzone |

### 4.2 解析服務 (`parser_service.py`)

**職責：** 將上傳檔案透過 markitdown 轉為 Markdown 字串，回寫 BlockFile。

**類別/介面定義：**

```python
from markitdown import MarkItDown

class ParserService:
    """檔案 → Markdown 轉換服務"""

    def __init__(self) -> None:
        self._md = MarkItDown()

    def convert(self, storage_path: str) -> str:
        """
        將指定檔案轉為 Markdown。

        Args:
            storage_path: 檔案在 storage/ 的絕對路徑

        Returns:
            轉換後的 Markdown 文字

        Raises:
            ParseError: markitdown 轉換失敗或格式不支援
        """
        ...
```

**核心函數：**
| 函數名稱 | 輸入參數 | 回傳值 | 說明 |
|----------|----------|--------|------|
| convert | (storage_path: str) | str | 單檔轉 Markdown |
| convert_and_persist | (file_id: str, session) | BlockFile | 轉換並回寫 markdown_content / parse_status |

**內部流程：**
1. 讀取 BlockFile.storage_path。
2. 呼叫 `MarkItDown().convert(path)`，取 `.text_content`。
3. 成功 → 寫入 `markdown_content`、`parse_status='success'`；區塊 status 轉 `ready`。
4. 失敗 → 記 `parse_error`、`parse_status='failed'`；區塊 status 轉 `error`。

### 4.3 LLM 客戶端 (`llm_client.py`)

**職責：** 封裝 Google Generative AI（`google-genai`）對 Gemma 模型的呼叫，提供串流生成與 function calling；集中管理 API 金鑰與模型設定。

**類別/介面定義：**

```python
from google import genai
from google.genai import types
from typing import Iterator

class LLMClient:
    """google-genai (Gemma) 封裝"""

    def __init__(self, api_key: str, model: str = "gemma-4-31b-it") -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def stream_chat(
        self,
        system: str,
        contents: list[dict],
        tools: list[dict] | None = None,
        max_output_tokens: int = 4096,
    ) -> Iterator[dict]:
        """
        串流呼叫 Gemma，逐塊 yield 事件（文字增量 / function call）。

        Args:
            system: 系統提示（含區塊 Markdown 與角色設定），以 config.system_instruction 傳入
            contents: 對話歷史（僅該區塊），轉為 google-genai contents（role: "user"/"model"）
            tools: function declarations（如 generate_chart），以 types.Tool(function_declarations=[...]) 包裝
            max_output_tokens: 生成上限

        Yields:
            dict: {"type": "text"|"function_call"|"done", ...}

        Raises:
            LLMError: API 呼叫失敗（金鑰無效、逾時、速率限制）
        """
        # config = types.GenerateContentConfig(
        #     system_instruction=system,
        #     tools=[types.Tool(function_declarations=tools)] if tools else None,
        #     max_output_tokens=max_output_tokens,
        # )
        # for chunk in self._client.models.generate_content_stream(
        #     model=self._model, contents=contents, config=config):
        #     # 文字增量：chunk.text
        #     # function call：chunk.candidates[0].content.parts[i].function_call (.name / .args)
        ...
```

**設計要點：**
- 模型預設 `gemma-4-31b-it`（可經環境變數 `LLM_MODEL` 切換）。Gemma 4 原生支援 function calling、結構化 JSON 輸出與 system instruction，介面相容 Gemini API 慣例。
- 使用 **function calling**：定義 `generate_chart` function declaration，讓模型以結構化參數回傳 Chart Spec，避免解析自由文字；從回應的 `part.function_call`（`.name` / `.args`）取出。
- 串流用 `client.models.generate_content_stream(...)`；系統提示走 `config.system_instruction`。
- API 金鑰（`GOOGLE_API_KEY`）只存在後端 `.env`，前端不接觸。

### 4.4 Agent 編排服務 (`agent_service.py`)

**職責：** 針對單一區塊組裝上下文、驅動對話、將模型的圖表工具呼叫轉為 ChartSpec。**區塊隔離的執行核心。**

**核心函數：**
| 函數名稱 | 輸入參數 | 回傳值 | 說明 |
|----------|----------|--------|------|
| build_system_prompt | (block_id, session) | str | 組裝該區塊所有 BlockFile 的 Markdown + Agent 角色與圖表建議準則 |
| stream_reply | (block_id, user_msg, session) | Iterator[dict] | 存 user 訊息 → 串流模型回應 → 偵測 generate_chart 工具 → 存 assistant 訊息與 ChartSpec |

**build_system_prompt 內容準則：**
- 角色：「你是這個區塊的專屬資料視覺化助理，只負責目前提供的檔案。」
- 附上該區塊**所有** BlockFile 的 markdown_content（以 `WHERE block_id` 取得）。
- 首次對話主動提出 2–3 個圖表建議（含理由與適用維度）。
- 明確指示：需求釐清後，呼叫 `generate_chart` 工具輸出 Chart Spec。

**generate_chart function declaration（節錄，google-genai `function_declarations` 格式）：**
```json
{
  "name": "generate_chart",
  "description": "在使用者確認需求後，產生要在區塊內渲染的圖表規格",
  "parameters": {
    "type": "object",
    "properties": {
      "chart_type": {"type": "string", "enum": ["bar","line","pie","area","scatter","radar","boxplot","heatmap","treemap","kpi","gauge","table"]},
      "title": {"type": "string"},
      "echarts_option": {"type": "object", "description": "可直接餵給 ECharts 的 option；kpi/table 則用約定結構"}
    },
    "required": ["chart_type", "echarts_option"]
  }
}
```

**內部流程（stream_reply）：**
1. 以 `block_id` 存入 user ChatMessage。
2. `build_system_prompt(block_id)` 組裝上下文（**僅該區塊**）。
3. 取該區塊對話歷史（`idx_messages_block`）作為 messages。
4. 呼叫 `llm_client.stream_chat(...)`，透過 SSE 逐塊轉發文字給前端。
5. 若出現 `generate_chart` 工具呼叫 → 交 `chart_service` 驗證 → 新增 ChartSpec（version+1、is_active=1、舊版設 0）→ 以 SSE 事件 `chart` 推送給前端。
6. 完成後存 assistant ChatMessage，區塊 status → `done`。

### 4.5 圖表服務 (`chart_service.py`)

**職責：** 驗證與正規化模型產出的 Chart Spec，確保前端可安全渲染。

**核心函數：**
| 函數名稱 | 輸入參數 | 回傳值 | 說明 |
|----------|----------|--------|------|
| validate_spec | (chart_type: str, option: dict) | dict | 檢查必要欄位、type 合法、大小限制；回傳正規化 option |
| persist_spec | (block_id, chart_type, option, title, session) | ChartSpec | 版本化寫入，舊版 is_active=0 |

### 4.6 資料存取層 (`repo.py`)

**職責：** 集中所有 CRUD，**強制以 block_id/dashboard_id 過濾**，是區塊隔離的資料閘門。

**核心函數（節錄）：**
| 函數名稱 | 輸入參數 | 回傳值 | 說明 |
|----------|----------|--------|------|
| create_block | (dashboard_id, title, session) | Block | 新增區塊 |
| get_block_files | (block_id, session) | list[BlockFile] | 取該區塊全部檔案 |
| get_messages | (block_id, session) | list[ChatMessage] | 取該區塊對話 |
| get_active_chart | (block_id, session) | ChartSpec \| None | 取目前顯示圖表 |
| delete_block | (block_id, session) | None | 級聯刪除 |

### 4.7 前端區塊元件 (`Block.tsx`)

**職責：** 實作單一區塊 UI 與狀態機，串接檔案拖放、對話、圖表渲染。

**狀態機：** `empty → parsing → ready → charting → done`（任一步錯誤 → `error`，可重試）。

**內部流程：**
1. `empty`：顯示 FileDropzone（拖放/選檔/載入範例）。
2. 上傳後呼叫 `POST /api/blocks/{id}/files` → `parsing`。
3. 解析成功 → `ready`，自動開啟 ChatPanel 並發出首則請求取得圖表建議。
4. 使用者對話（SSE）→ 收到 `chart` 事件 → `done`，ChartView 以 ECharts 渲染。
5. 使用者可再開 ChatPanel 要求修改 → 產生新版 ChartSpec → ChartView 更新。

---

## 5. 介面設計

### 5.1 使用者介面 (UI) 設計

**頁面清單：**
| 頁面名稱 | 路徑 | 功能說明 | 主要元件 |
|----------|------|----------|----------|
| 儀表板工作區 | `/` | 主畫面：區塊自由組合、編輯 | DashboardCanvas, Block, Toolbar |
| 展示模式 | `/present` | 隱藏編輯控制項的匯報畫面 | PresentMode, ChartView |

**儀表板工作區**
- **URL**: `/`
- **功能**：新增/排版/刪除區塊；每個區塊內完成「拖檔 → 解析 → 對話 → 出圖 → 修改」。
- **UI 元件**：
  - Toolbar：「＋ 新增區塊」、主題切換、進入展示模式。
  - DashboardCanvas：react-grid-layout 可拖拉縮放網格。
  - Block：含 FileDropzone / ChatPanel / ChartView，右上角有重命名、刪除、複製。
- **互動行為**：
  1. 點「＋」新增空區塊。
  2. 拖檔或選檔進區塊 → 顯示解析進度。
  3. 解析完成 → 對話面板出現 AI 圖表建議。
  4. 一問一答 → 確認 → 圖表渲染於區塊內。
  5. 隨時再開對話 → 修改圖表。
- **資料來源**：`/api/dashboards`, `/api/blocks`, SSE `/api/blocks/{id}/chat`。

### 5.2 API 設計

**API 端點清單：**
| 方法 | 端點 | 功能 | 請求格式 | 回應格式 |
|------|------|------|----------|----------|
| POST | /api/dashboards | 建立儀表板 | JSON | JSON |
| GET | /api/dashboards/{id} | 取儀表板（含區塊） | - | JSON |
| PUT | /api/dashboards/{id}/layout | 更新版面 | JSON | JSON |
| POST | /api/blocks | 建立區塊 | JSON | JSON |
| GET | /api/blocks/{id} | 取區塊完整狀態 | - | JSON |
| PATCH | /api/blocks/{id} | 更新標題/位置 | JSON | JSON |
| DELETE | /api/blocks/{id} | 刪除區塊 | - | JSON |
| POST | /api/blocks/{id}/files | 上傳檔案（觸發解析） | multipart | JSON |
| POST | /api/blocks/{id}/chat | 對話（SSE 串流） | JSON | text/event-stream |
| GET | /api/blocks/{id}/chart | 取目前圖表規格 | - | JSON |
| GET | /api/samples | 範例檔清單 | - | JSON |
| POST | /api/blocks/{id}/samples/{sampleId} | 載入範例到區塊 | - | JSON |

**API 詳細規格：**

**`POST /api/blocks/{id}/files`**
- **功能**：上傳一或多個檔案到區塊，落地後同步觸發 markitdown 解析。
- **請求**：`multipart/form-data`，欄位 `files[]`。
- **回應**：
  ```json
  {
    "status": "success",
    "data": {
      "block_id": "b-123",
      "files": [
        {"id": "f-1", "filename": "營收.xlsx", "parse_status": "success"}
      ],
      "block_status": "ready"
    }
  }
  ```
- **錯誤碼**：
  | 狀態碼 | 說明 |
  |--------|------|
  | 400 | 檔案格式不支援 / 超過大小上限 |
  | 404 | 區塊不存在 |
  | 422 | markitdown 解析失敗（含 parse_error） |

**`POST /api/blocks/{id}/chat`（SSE）**
- **功能**：向該區塊 Agent 發送訊息，串流回傳文字與圖表事件。
- **請求**：
  | 參數名 | 類型 | 必填 | 說明 |
  |--------|------|------|------|
  | message | string | Y | 使用者訊息 |
- **回應**：`text/event-stream`，事件類型：
  ```
  event: text   data: {"delta": "我建議用..."}
  event: chart  data: {"chart_type":"bar","echarts_option":{...},"version":2}
  event: done   data: {"block_status":"done"}
  ```
- **錯誤碼**：
  | 狀態碼 | 說明 |
  |--------|------|
  | 404 | 區塊不存在 |
  | 429 | LLM 速率限制 |
  | 502 | LLM API 呼叫失敗 |

---

## 6. 安全設計

### 6.1 認證機制
- **認證方式**：MVP 為單機單人，**不含使用者認證**。
- **API 金鑰保護**：`GOOGLE_API_KEY` 僅存後端 `.env`，前端一律經後端代理呼叫 LLM，金鑰不外露。

### 6.2 授權機制
- MVP 無多角色；所有操作皆為本機使用者。未來擴充 RBAC 時再加。

### 6.3 資料安全
- **敏感資料處理**：檔案內容會送往 Google Gemma API，前端於首次上傳時顯示提示，敏感資料由使用者自行決定是否上傳。
- **輸入驗證**：檔案類型白名單（pdf/xlsx/xls/docx/csv/txt）、大小上限（預設 20MB，可設定）。以 Pydantic 驗證 API 請求。
- **路徑安全**：上傳檔以 UUID 重新命名落地 storage/，避免路徑穿越。
- **Chart Spec 安全**：`chart_service.validate_spec` 白名單 chart_type、限制 option 大小，前端只渲染 ECharts option，不執行任意程式碼。
- **CORS**：僅允許前端開發來源（`http://localhost:5173`）。

---

## 7. 錯誤處理與日誌

### 7.1 錯誤處理策略
| 錯誤類型 | 處理方式 | 用戶提示 | 日誌級別 |
|----------|----------|----------|----------|
| 檔案格式不支援 | 回 400，不落地 | 「此格式暫不支援，請用 PDF/Excel/Word」 | WARNING |
| 檔案過大 | 回 400 | 「檔案超過 20MB 上限」 | WARNING |
| markitdown 解析失敗 | 記 parse_error，區塊 status=error | 「解析失敗，可重試或換檔」+ 重試鈕 | ERROR |
| LLM 暫時性錯誤（5xx/429/網路） | 後端指數退避自動重試（最多 LLM_MAX_RETRIES 次） | 對使用者透明；仍失敗才回 error 事件 | WARNING |
| LLM 呼叫失敗（重試後仍失敗/4xx） | 串流中送 SSE `error` 事件（含真因），不中斷連線 | 「AI 服務暫時無法使用：<原因>」 | ERROR |
| Chart Spec 驗證失敗 | 要求 Agent 重新產生一次 | 對使用者透明（自動重試） | WARNING |
| 區塊不存在 | 回 404 | 「找不到此區塊」 | INFO |

**送出頻率管控與重試（避免觸發免費層限制與 Gemma 端暫時性 500）：**
- **全域節流**：後端以 token bucket（`LLM_MAX_RPM` / `LLM_BURST`）對所有區塊/請求統一限速，必要時排隊等待，使送往 Gemma 的請求穩定低於速率上限。
- **暫時性重試**：`llm_client.stream_chat` 對 5xx/429/網路錯誤（且尚未輸出任何內容時）指數退避重試最多 `LLM_MAX_RETRIES` 次；4xx 用戶端錯誤不重試。
- **不中斷連線**：重試後仍失敗，於 SSE 串流送出 `error` 事件並以 `done` 收尾，前端顯示友善訊息，伺服器不 500。

### 7.2 日誌規範
- **日誌格式**：`%(asctime)s %(levelname)s %(name)s [block=%(block_id)s] %(message)s`。
- **日誌級別**：DEBUG/INFO/WARNING/ERROR/CRITICAL。
- **日誌儲存**：本機 `backend/logs/app.log`（rotating），演示情境保留最近數日。
- **敏感遮蔽**：日誌不記錄 API 金鑰與完整檔案內容（僅記檔名與長度）。

---

## 8. 測試策略

### 8.1 測試範圍
| 測試類型 | 測試範圍 | 工具 |
|----------|----------|------|
| 單元測試 | parser_service、chart_service、repo（block_id 過濾） | pytest |
| 整合測試 | 檔案上傳→解析→對話→出圖 全流程 | pytest + httpx |
| 隔離測試 | 兩區塊互不污染（上下文/圖表/對話） | pytest |
| 前端元件測試 | Block 狀態機、ChartView 渲染 | Vitest + React Testing Library |
| 功能測試 | 拖放、SSE 串流、修改圖表 | 手動 + Playwright（選配） |

### 8.2 測試案例概要
| 測試案例 ID | 測試項目 | 預期結果 | 優先級 |
|-------------|----------|----------|--------|
| TC-001 | 上傳 Excel 並解析 | parse_status=success，markdown 非空 | 高 |
| TC-002 | 首次對話取得圖表建議 | 回傳 ≥2 種圖表建議 | 高 |
| TC-003 | 確認後產生 bar 圖 | 收到 chart 事件，option 合法 | 高 |
| TC-004 | 要求改為 line 圖 | 產生 version=2 且 is_active=1 | 高 |
| TC-005 | 區塊 A 對話不影響區塊 B | B 的上下文/圖表不變 | 高 |
| TC-006 | 上傳不支援格式 | 回 400，友善提示 | 中 |
| TC-007 | 載入範例檔一鍵演示 | 區塊進入 ready | 中 |

---

## 9. 部署與運維

### 9.1 環境需求
| 環境 | 規格需求 |
|------|----------|
| 作業系統 | Windows 11 / macOS / Linux（本機） |
| Python 版本 | 3.11+ |
| Node.js 版本 | 18+ |
| 資料庫 | SQLite（內建，免安裝） |
| 記憶體 | 建議 8GB+ |
| 網路 | 需可連線 Google Generative AI API（或內網代理） |

### 9.2 環境變數配置
| 變數名稱 | 說明 | 範例值 | 必填 |
|----------|------|--------|------|
| GOOGLE_API_KEY | Google API 金鑰 | AIza... | Y |
| LLM_MODEL | 使用模型 | gemma-4-31b-it | N |
| LLM_MAX_RPM | 每分鐘 LLM 呼叫上限（<=0 不限制） | 10 | N |
| LLM_BURST | 可瞬間累積的請求數 | 3 | N |
| LLM_MAX_RETRIES | 暫時性錯誤重試次數 | 3 | N |
| DATABASE_URL | 資料庫連線 | sqlite:///app.db | N |
| MAX_UPLOAD_MB | 上傳大小上限 | 20 | N |
| CORS_ORIGINS | 允許前端來源 | http://localhost:5173 | N |

### 9.3 啟動與停止程序
```bash
# 後端
cd backend
python -m venv venv
.\venv\Scripts\activate          # Windows；macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 前端（另一終端）
cd frontend
npm install
npm run dev                       # Vite dev server, http://localhost:5173
```

---

## 10. 實作路徑 (Implementation Roadmap)

**此章節為 AI Coding Agent 的執行指南，請依序完成每個階段。每個階段對應 TASK.md 的任務。**

### 階段 1：環境建置與專案初始化

**步驟 1.1：建立目錄結構**
```bash
mkdir -p backend/app/{routers,services,repositories} backend/samples backend/storage
mkdir -p frontend/src/{store,api,components,types,styles}
```

**步驟 1.2：後端虛擬環境與依賴 `backend/requirements.txt`**
```
fastapi
uvicorn[standard]
sqlalchemy
pydantic
pydantic-settings
python-multipart
markitdown
google-genai
```
```bash
cd backend && python -m venv venv && .\venv\Scripts\activate && pip install -r requirements.txt
```

**步驟 1.3：`.gitignore`**
```
venv/
__pycache__/
*.pyc
.env
*.db
backend/storage/
backend/logs/
node_modules/
frontend/dist/
```

**步驟 1.4：前端初始化**
```bash
cd frontend && npm create vite@latest . -- --template react-ts
npm install zustand echarts echarts-for-react react-grid-layout @dnd-kit/core
```

**預期產出**：可啟動的前後端骨架。

---

### 階段 2：資料庫與模型

**步驟 2.1：`database.py`** — engine、SessionLocal、`init_db()`、`get_session()` 依賴。
**步驟 2.2：`models.py`** — 依 §3.3 定義 Dashboard/Block/BlockFile/ChatMessage/ChartSpec，設定 CASCADE 關聯與索引。
**步驟 2.3：`schemas.py`** — 依 §5.2 定義請求/回應 Pydantic 模型。
**步驟 2.4：`repositories/repo.py`** — 依 §4.6 實作 CRUD（強制 block_id 過濾）。

**預期產出**：`init_db()` 可建表，CRUD 單元測試通過。

---

### 階段 3：核心後端服務

**開發順序（依相依性）：**
1. `upload_service.py` — 檔案驗證與落地（其他服務的前置）。
2. `parser_service.py` — markitdown 轉換（餵資料給 Agent）。
3. `llm_client.py` — google-genai（Gemma）封裝（Agent 的底層）。
4. `chart_service.py` — Chart Spec 驗證。
5. `agent_service.py` — 組裝區塊上下文、串流、工具呼叫（整合前四者）。

**步驟 3.x**：逐一實作，對 parser/chart/repo 撰寫單元測試（含 TC-005 隔離測試）。

**預期產出**：所有服務可獨立測試通過。

---

### 階段 4：API 路由

**步驟 4.1：`main.py`** — 建立 app、CORS、掛載 routers、啟動 `init_db()`。
**步驟 4.2：`routers/dashboards.py`、`blocks.py`** — CRUD 與版面。
**步驟 4.3：`routers/files.py`** — 上傳 + 同步解析。
**步驟 4.4：`routers/chat.py`** — SSE 串流對話（`StreamingResponse`）。
**步驟 4.5：`routers/samples.py`** — 範例清單與載入。

**預期產出**：Swagger `/docs` 可操作全部端點。

---

### 階段 5：前端實作

**步驟 5.1：`api/` + `store/`** — API client、SSE 封裝、Zustand stores。
**步驟 5.2：`DashboardCanvas.tsx`** — react-grid-layout 畫布、新增區塊。
**步驟 5.3：`Block.tsx`** — §4.7 狀態機。
**步驟 5.4：`FileDropzone.tsx`** — dnd-kit 拖放/選檔/載入範例。
**步驟 5.5：`ChatPanel.tsx`** — SSE 串流對話 UI。
**步驟 5.6：`ChartView.tsx`** — echarts-for-react 依 Chart Spec 渲染，支援 KPI/table。
**步驟 5.7：`PresentMode.tsx`** — 展示模式與 PNG 匯出。

**預期產出**：完整可操作的儀表板 UI。

---

### 階段 6：範例素材、整合測試與文件

**步驟 6.1**：於 `backend/samples/` 放置營收 Excel、市場報告 PDF、會議紀要 Word，接上 `/api/samples`。
**步驟 6.2**：跑 §8.2 全部測試案例（重點 TC-005 區塊隔離、TC-003/004 出圖與修改）。
**步驟 6.3**：撰寫 `README.md`（啟動步驟、演示腳本）。
**步驟 6.4**：最終確認
```bash
# 後端
uvicorn app.main:app --reload --port 8000
# 前端
npm run dev   # 開 http://localhost:5173，跑一次完整演示流程
```

**預期產出**：可在課堂交付演示的完整系統。

---

> 本 SDD 依 PRD v1.0 生成，後續將據「§10 實作路徑」拆解為 `TASK.md` 逐步開發。
