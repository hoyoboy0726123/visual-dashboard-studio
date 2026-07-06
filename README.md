# 視覺化儀表板工作室（Visual Dashboard Studio）

一個**區塊化、可自由組合**的動態儀表板：把 PDF / Excel / Word 拖進區塊，經 **microsoft/markitdown**
轉為 Markdown，區塊內建的 **AI Agent（Google Gemma `gemma-4-31b-it`）** 以對話方式協助釐清需求、
生成並修改動態圖表。**每個區塊的 AI 只負責自己的檔案，區塊間互相獨立。**

---

## 🚀 快速開始（Windows，最省事）

Clone 專案後，**雙擊 `start.bat`** —— 就這樣，其他都自動完成：

1. 偵測 Python 3.11+ 與 Node.js 18+（缺少會提示下載連結）。
2. 後端未安裝 → 自動建立 `backend\venv` 並安裝依賴。
3. `backend\.env` 不存在 → 由範本自動建立。
4. 前端未安裝 → 自動 `npm install`。
5. 兩邊就緒後，啟動服務並**自動開啟瀏覽器** → http://localhost:5173

> - 停止服務：雙擊 **`stop.bat`**（或關閉 EDS-Backend / EDS-Frontend 兩個視窗）。
> - 首次執行需下載依賴（需網路、數分鐘）；之後再執行會略過安裝、直接啟動。
> - **金鑰**：可先不填就能瀏覽介面與圖表範例；要「對話出圖」時，在介面點 **⚙️ API 設定** 填入 Google API 金鑰即可（見下方操作說明）。

---

## 📖 操作說明

### 工具列（左上）
| 按鈕 | 功能 |
|------|------|
| **＋ 新增區塊** | 在畫布加入一個空區塊 |
| **▶ 展示模式** | 隱藏所有編輯控制項、只留圖表，適合向上匯報；再按「◀ 結束展示」返回 |
| **🌙 深色 / ☀️ 淺色** | 一鍵切換深/淺色主題（會記住偏好） |
| **🖼️ 圖表範例** | 彈出畫廊，一次瀏覽系統支援的 12 種圖表（範例資料） |
| **⚙️ API 設定** | 輸入 / 測試連線 / 儲存 Google API 金鑰（存到後端 .env，即時生效） |

### 一個區塊的操作流程
1. **新增區塊**：點「＋ 新增區塊」。
2. **餵資料**：把檔案**拖進區塊**、點區塊內拖放區**選檔**，或點 **「載入範例」**（營收 / 市場 / 會議）。
   - 支援 PDF / Excel / Word / CSV / TXT；系統以 markitdown 解析成 Markdown，狀態轉為 `ready`。
3. **與 AI 對話**：區塊內 AI 會**主動建議**可畫的圖表；在對話框輸入需求，例如
   「幫我看各產品線 12 個月的營收趨勢」。回覆支援 **Markdown 與表格**顯示。
4. **生成圖表**：確認後 AI 產出圖表並即時渲染，狀態轉 `done`。
5. **對話修改**：隨時再輸入「改成折線圖」「只看前 5 名」「換成圓餅圖」等，圖表即時更新。
6. **多區塊獨立**：多開幾個區塊、放不同檔案 —— 每個區塊的 AI 只看自己的檔案，互不干擾。

### 區塊卡上的操作
- **拖曳標題列**：移動區塊位置；**右下角**可拖曳**縮放**大小。
- **✏️**：重新命名區塊　|　**🗑️**：刪除區塊　|　圖表右上 **⬇ PNG**：匯出圖片。

### 設定 API 金鑰（⚙️ API 設定）
1. 前往 <https://aistudio.google.com/apikey> 登入 Google 帳號 → 「Create API key」。
2. 複製金鑰（`AIza` 開頭）→ 貼進「API 設定」欄位。
3. 按 **🔌 測試連線** 確認可用 → 按 **儲存**（即時生效，無需重啟）。

> 重新整理頁面會**保留**你的儀表板、區塊、對話與圖表（存於後端）。

---

## 📦 打包成單一 exe（免安裝散布）

想產出一個**單一 exe**（內含前後端，終端使用者不需裝 Python/Node）：

雙擊 **`build_exe.bat`** → 產出 `dist_exe\VisualDashboardStudio.exe`。

把該 exe 交給對方雙擊即可：啟動內嵌服務並自動開瀏覽器（http://127.0.0.1:8000）；
`.env` / 資料庫 / 上傳檔會建立在 **exe 所在資料夾**，可用介面「⚙️ API 設定」填金鑰。
（首次啟動較慢、檔案較大屬正常，因內含各格式解析。）

---

## 🛠 手動安裝（進階 / 非 Windows）

**環境**：Python 3.11+、Node.js 18+、一組 Google API 金鑰。

**後端**
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate      # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # macOS/Linux: cp .env.example .env
# 編輯 .env 填入 GOOGLE_API_KEY（或啟動後用介面「API 設定」填）
uvicorn app.main:app --reload --port 8000     # Swagger 於 /docs
```

**前端（另一個終端）**
```bash
cd frontend
npm install
npm run dev      # http://localhost:5173（/api 自動代理到 8000）
```

**測試**
```bash
cd backend
python -m pytest tests/ -q     # 35 個測試：repo 隔離 / 解析 / 圖表 / Agent 隔離 / API / SSE / 重試
```

---

## 📊 支援的圖表（12 種）
長條 bar、折線 line、圓餅 pie、面積 area、散佈 scatter、雷達 radar、盒鬚 boxplot、
熱力 heatmap、矩形樹圖 treemap、儀表盤 gauge、KPI 卡、互動表格 table。

## 🧱 技術棧
- 前端：React 18 + TypeScript + Vite + Zustand + react-grid-layout + Apache ECharts + react-markdown
- 後端：FastAPI + SQLAlchemy(SQLite) + markitdown + google-genai(Gemma)、SSE 串流、節流 + 暫時性重試

## 📁 專案結構
```
exec-dashboard-studio/
├── start.bat / stop.bat / build_exe.bat   # 一鍵安裝啟動 / 停止 / 打包 exe
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI 進入點（CORS、init_db、掛載路由、serve 前端）
│   │   ├── runtime.py         # dev / exe 兩模式的路徑處理
│   │   ├── config.py          # 設定（GOOGLE_API_KEY / LLM_MODEL 等）
│   │   ├── models.py          # 5 張表（含 CASCADE 與索引）
│   │   ├── routers/           # dashboards / blocks / files / samples / chat(SSE) / settings
│   │   └── services/          # upload / parser(markitdown) / llm(google-genai) / chart / agent
│   ├── samples/               # 範例檔（營收/市場/會議）
│   └── tests/                 # pytest
└── frontend/src/
    ├── api/  store/  types/
    └── components/            # DashboardCanvas / Block / FileDropzone / ChatPanel /
                               # ChartView / ChartGallery / SettingsModal / ErrorBoundary
```

## 📝 文件
[`PRD.md`](PRD.md)、[`SDD.md`](SDD.md)、[`TASK.md`](TASK.md)、[`CHANGELOG.md`](CHANGELOG.md)、架構圖 [`docs/diagrams/`](docs/diagrams)

## 備註
- 未設定 `GOOGLE_API_KEY` 時，上傳/解析/介面/圖表範例皆可用；「對話出圖」會回友善提示（不會崩潰）。
- MVP 為單機/單人演示，未含帳號登入、雲端永久儲存等（見 PRD §6 非 MVP 範圍）。
