# 開發任務清單 (TASK.md)

> 由 prd-sdd-studio 依 SDD「§10 實作路徑」規劃。commit 時對應前綴 `[TASK-NNN]`。
> 狀態圖例：⬜ 待辦 ｜ 🔵 進行中 ｜ ✅ 完成 ｜ ⏸ 阻塞

## 進度總覽
- 總任務數：13
- 已完成：13 / 13 ✅ 全部完成
- 目前進行：（開發完成）

## 任務清單

### TASK-001 — 專案初始化與前後端骨架
- **狀態**：✅ 完成（骨架建立 + Python 語法驗證通過；實際啟動待 `pip install` / `npm install`）
- **對應 SDD**：§10 階段 1（步驟 1.1～1.4）、§2.3 目錄結構
- **內容**：
  - 建立 `backend/`（app/routers、services、repositories、samples、storage）與 `frontend/` 目錄。
  - 後端 `requirements.txt`（fastapi、uvicorn、sqlalchemy、pydantic、pydantic-settings、python-multipart、markitdown、google-genai）。
  - 前端 Vite React-TS 專案，安裝 zustand、echarts、echarts-for-react、react-grid-layout、@dnd-kit/core。
  - 建立 `.gitignore`、`backend/.env.example`（GOOGLE_API_KEY 等）、`backend/app/config.py`（Pydantic Settings）。
- **驗收**：後端可 `uvicorn app.main:app` 起一個空 app；前端 `npm run dev` 可開啟頁面。
- **產出檔案**：`backend/requirements.txt`, `.gitignore`, `backend/app/config.py`, `backend/.env.example`, `frontend/package.json` 等骨架。

### TASK-002 — 資料庫連線與 ORM 模型
- **狀態**：✅ 完成（實跑 init_db + 新增/查詢 + 級聯刪除 + 索引驗證全通過）
- **對應 SDD**：§10 階段 2（步驟 2.1～2.2）、§3.3 資料表、§3.4 關聯
- **內容**：
  - `database.py`：SQLAlchemy engine、SessionLocal、`init_db()`、`get_session()` 依賴。
  - `models.py`：Dashboard / Block / BlockFile / ChatMessage / ChartSpec 五張表，含 CASCADE 關聯與 §3.3 索引。
- **驗收**：`init_db()` 成功建表；可插入/查詢一筆 Dashboard→Block→BlockFile。
- **產出檔案**：`backend/app/database.py`, `backend/app/models.py`

### TASK-003 — Pydantic Schemas 與資料存取層 (repo)
- **狀態**：✅ 完成（repo 隔離/版本化/級聯 3 測試通過；schemas 匯入+驗證通過）
- **對應 SDD**：§10 階段 2（步驟 2.3～2.4）、§4.6 資料存取層、§5.2 API 模型
- **內容**：
  - `schemas.py`：依 §5.2 定義請求/回應模型（區塊、檔案、對話、圖表、儀表板）。
  - `repositories/repo.py`：CRUD，**強制以 block_id / dashboard_id 過濾**（區塊隔離資料閘門）。
- **驗收**：對 repo 的 `get_block_files`/`get_messages`/`get_active_chart` 撰寫並跑通單元測試（含跨區塊查詢不外洩）。
- **產出檔案**：`backend/app/schemas.py`, `backend/app/repositories/repo.py`, `backend/tests/test_repo.py`

### TASK-004 — 上傳服務與 markitdown 解析服務
- **狀態**：✅ 完成（upload 白名單/大小/UUID 落地 + parser 成功/失敗流程實測通過；markitdown 以 fake converter 驗證）
- **對應 SDD**：§10 階段 3（1、2）、§4.2 解析服務、§6.3 資料安全
- **內容**：
  - `upload_service.py`：格式白名單（pdf/xlsx/xls/docx/csv/txt）、大小上限、UUID 重新命名落地 storage/。
  - `parser_service.py`：`MarkItDown().convert()` 轉 Markdown，`convert_and_persist` 回寫 markdown_content / parse_status。
- **驗收**：對範例 Excel/PDF/Word 解析成功率 ≥ 95%（PRD 成功指標）；失敗有 parse_error。對 parser 純邏輯寫單元測試。
- **產出檔案**：`backend/app/services/upload_service.py`, `parser_service.py`, `backend/tests/test_parser.py`

### TASK-005 — LLM 客戶端與圖表規格服務
- **狀態**：✅ 完成（normalize_chunk 解析 + chart 驗證/declaration/版本化實測通過；google-genai 以注入 client 設計）
- **對應 SDD**：§10 階段 3（3、4）、§4.3 LLM 客戶端、§4.5 圖表服務
- **內容**：
  - `llm_client.py`：封裝 google-genai（Gemma `gemma-4-31b-it`）、串流 `generate_content_stream`、`generate_chart` function declaration；金鑰（GOOGLE_API_KEY）只讀 `.env`。
  - `chart_service.py`：`validate_spec`（白名單 chart_type、限制 option 大小）、`persist_spec`（版本化、舊版 is_active=0）。
- **驗收**：chart_service 驗證邏輯單元測試通過（合法/非法 chart_type、超大 option）。llm_client 以 mock 驗證串流事件解析。
- **產出檔案**：`backend/app/services/llm_client.py`, `chart_service.py`, `backend/tests/test_chart.py`

### TASK-006 — Agent 編排服務（區塊隔離核心）
- **狀態**：✅ 完成（TC-005 區塊隔離實測通過：system prompt/圖表/對話皆只寫入自己區塊；含非法圖表 error 處理）
- **對應 SDD**：§10 階段 3（5）、§4.4 Agent 編排、§2.2 區塊隔離原則
- **內容**：
  - `agent_service.py`：`build_system_prompt`（組裝**該 block_id** 全部檔案 markdown + 角色 + 圖表建議準則）、`stream_reply`（存訊息 → 串流 → 偵測 generate_chart → 寫 ChartSpec → SSE 事件）。
- **驗收**：TC-005 區塊隔離測試——區塊 A 的上下文/對話/圖表完全不含區塊 B 資料。
- **產出檔案**：`backend/app/services/agent_service.py`, `backend/tests/test_isolation.py`

### TASK-007 — API 路由：儀表板 / 區塊 / 檔案 / 範例
- **狀態**：✅ 完成（TestClient 實測：儀表板/區塊 CRUD、上傳→解析→ready、壞格式 400、範例清單；multipart 真實走通）
- **對應 SDD**：§10 階段 4（4.1～4.3、4.5）、§5.2 API 規格
- **內容**：
  - `main.py`：建立 app、CORS、掛載路由、啟動 `init_db()`。
  - `routers/dashboards.py`、`blocks.py`（CRUD、版面）、`files.py`（上傳 + 同步解析）、`samples.py`（清單 + 載入）。
- **驗收**：Swagger `/docs` 可操作上述端點；上傳範例檔回傳 parse_status=success、block_status=ready（TC-001/007）。
- **產出檔案**：`backend/app/main.py`, `routers/dashboards.py`, `blocks.py`, `files.py`, `samples.py`

### TASK-008 — 對話 SSE 路由
- **狀態**：✅ 完成（TestClient 實測 SSE：text/chart/done 事件序列、圖表+對話+狀態寫入、未知區塊 404）
- **對應 SDD**：§10 階段 4（4.4）、§5.2 `POST /api/blocks/{id}/chat`
- **內容**：`routers/chat.py`：`StreamingResponse` 串流 text/chart/done 事件，串接 agent_service。
- **驗收**：首次對話回傳 ≥2 種圖表建議（TC-002）；確認後收到 chart 事件、option 合法（TC-003）；要求改圖產生 version=2（TC-004）。
- **產出檔案**：`backend/app/routers/chat.py`

### TASK-009 — 前端骨架：API Client、Store、DashboardCanvas
- **狀態**：✅ 完成（types/client/sse/store/DashboardCanvas；型別與後端契約一致，runtime 驗證於 TASK-013 preview）
- **對應 SDD**：§10 階段 5（5.1～5.2）、§5.1 UI、§4.7
- **內容**：
  - `api/`（REST client + SSE 封裝）、`store/`（Zustand：dashboard、blocks）、`types/`（含 ChartSpec 型別）。
  - `DashboardCanvas.tsx`：react-grid-layout 畫布、Toolbar「＋ 新增區塊」、主題切換。
- **驗收**：可新增/拖拉/縮放空區塊；版面變動呼叫 `PUT /layout`。
- **產出檔案**：`frontend/src/api/*`, `store/*`, `types/*`, `components/DashboardCanvas.tsx`

### TASK-010 — 前端區塊狀態機與檔案拖放
- **狀態**：✅ 完成（Block.tsx 狀態機 + 獨立載入 detail + 上傳/範例 ingest；FileDropzone 原生拖放；DashboardCanvas 改用 Block）
- **對應 SDD**：§10 階段 5（5.3～5.4）、§4.7 狀態機
- **內容**：
  - `Block.tsx`：empty→parsing→ready→charting→done→(error) 狀態機。
  - `FileDropzone.tsx`：dnd-kit 拖放 + 選檔 + 一鍵載入範例，串 `POST /files`。
- **驗收**：拖入範例檔後區塊顯示解析進度並轉 ready；不支援格式顯示友善提示（TC-006）。
- **產出檔案**：`frontend/src/components/Block.tsx`, `FileDropzone.tsx`

### TASK-011 — 前端對話面板（SSE）與圖表渲染（ECharts）
- **狀態**：✅ 完成（ChatPanel SSE 串流對話 + ChartView 支援 ECharts/KPI/表格；串入 Block 完成全鏈路，runtime 於 TASK-013 驗證）
- **對應 SDD**：§10 階段 5（5.5～5.6）、§5.2 SSE 事件
- **內容**：
  - `ChatPanel.tsx`：SSE 串流對話 UI、逐塊顯示、確認生成鈕。
  - `ChartView.tsx`：echarts-for-react 依 Chart Spec 渲染，支援 bar/line/pie/area/scatter/radar/boxplot/heatmap + KPI 卡 + 互動表格。
- **驗收**：完成「拖檔→解析→對話→出圖→對話改圖」全流程；首圖時間 ≤ 15s、改圖 ≤ 5s（PRD 指標，視環境）。
- **產出檔案**：`frontend/src/components/ChatPanel.tsx`, `ChartView.tsx`

### TASK-012 — 展示模式與圖表匯出
- **狀態**：✅ 完成（展示模式隱藏編輯控制項/停用拖拉、只呈現圖表；ECharts 圖表 PNG 匯出）
- **對應 SDD**：§10 階段 5（5.7）、PRD §4.8
- **內容**：`PresentMode.tsx`：隱藏編輯控制項的全畫布展示；單一圖表匯出 PNG。
- **驗收**：展示模式畫面乾淨無編輯鈕；圖表可匯出 PNG。
- **產出檔案**：`frontend/src/components/PresentMode.tsx`

### TASK-013 — 範例素材、整合測試與 README
- **狀態**：✅ 完成（3 範例檔 + 28 pytest 全綠 + 真實 server live 上傳/解析/SSE + 前端 tsc/vite build + README）
- **對應 SDD**：§10 階段 6、§8 測試策略
- **內容**：
  - 於 `backend/samples/` 放置營收 Excel、市場報告 PDF、會議紀要 Word，接上 `/api/samples`。
  - 跑 §8.2 全部測試案例（重點 TC-005 隔離、TC-003/004 出圖與改圖）。
  - 撰寫 `README.md`（啟動步驟 + 課堂演示腳本）。
- **驗收**：端到端跑通一次完整演示流程（PRD 成功指標「≤5 分鐘完成」）。
- **產出檔案**：`backend/samples/*`, `README.md`, `backend/tests/test_integration.py`
