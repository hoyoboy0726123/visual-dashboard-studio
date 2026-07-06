# 主管班動態儀表板框架（Executive Dashboard Studio）

一個**區塊化、可自由組合**的動態儀表板演示範例：把 PDF / Excel / Word 拖進區塊，
經 **microsoft/markitdown** 轉為 Markdown，區塊內建的 **AI Agent（Google Gemma `gemma-4-31b-it`）**
以對話方式協助釐清需求、生成並修改動態圖表。**每個區塊的 AI 只負責自己的檔案，區塊間互相獨立。**

- 前端：React 18 + TypeScript + Vite + Zustand + react-grid-layout + Apache ECharts
- 後端：FastAPI + SQLAlchemy(SQLite) + markitdown + google-genai(Gemma)
- 文件：見 [`PRD.md`](PRD.md)、[`SDD.md`](SDD.md)、[`TASK.md`](TASK.md)、[`CHANGELOG.md`](CHANGELOG.md)
- 架構圖：[`docs/diagrams/`](docs/diagrams)

---

## 0. 一鍵安裝與啟動（Windows，最省事）

Clone 專案後，**雙擊 `start.bat`** 即可。它會自動：
1. 偵測 Python 3.11+ 與 Node.js 18+（缺少會提示下載連結）。
2. 若後端尚未安裝 → 建立 `backend\venv` 並 `pip install -r requirements.txt`。
3. 若 `backend\.env` 不存在 → 由範本建立（記得填 `GOOGLE_API_KEY`）。
4. 若前端尚未安裝 → `npm install`。
5. 兩邊就緒後，啟動後端(8000)+前端(5173)並自動開啟瀏覽器。

- 停止服務：雙擊 **`stop.bat`**（或關閉 EDS-Backend / EDS-Frontend 兩個視窗）。
- 首次執行會下載依賴，需要網路、耗時數分鐘；之後再執行會略過安裝、直接啟動。
- 未填 `GOOGLE_API_KEY` 仍可上傳/解析/瀏覽介面與圖表範例，只有「對話出圖」需要金鑰。

> 非 Windows 或想手動控制，見下方章節。

---

## 1. 環境需求
- Python 3.11+
- Node.js 18+
- 一組 **Google API 金鑰**（於 <https://aistudio.google.com/> 取得，供 `gemma-4-31b-it` 使用）

## 2. 後端啟動

```bash
cd backend
python -m venv venv
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt

# 設定金鑰
cp .env.example .env      # Windows: copy .env.example .env
# 編輯 .env，填入 GOOGLE_API_KEY=你的金鑰

# 啟動（http://localhost:8000，Swagger 於 /docs）
uvicorn app.main:app --reload --port 8000
```

## 3. 前端啟動（另一個終端）

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173（/api 自動代理到 8000）
```

開瀏覽器到 <http://localhost:5173>。

## 4. 測試

```bash
cd backend
python -m pytest tests/ -q     # 28 個測試：repo 隔離 / 解析 / 圖表 / Agent 隔離 / API / SSE
```

---

## 5. 課堂演示腳本（約 5 分鐘）

1. **新增區塊**：點左上「＋ 新增區塊」，畫布出現一個空區塊。
2. **餵資料**：把 `backend/samples/營收.xlsx` 拖進區塊（或點區塊內的「載入範例」）。
   - 系統以 markitdown 解析成 Markdown，區塊狀態轉為 `ready`。
3. **AI 諮詢**：區塊內 AI 主動建議圖表方向（例如「用長條圖看月營收趨勢」）。
   在對話框回覆需求，例如：「幫我看各產品線 12 個月的營收趨勢」。
4. **生成圖表**：確認後 AI 呼叫 `generate_chart`，區塊內即時渲染 ECharts 圖表，狀態轉 `done`。
5. **對話修改**：再輸入「改成折線圖」「只看產品線A」等，圖表即時更新（版本遞增）。
6. **多區塊獨立**：再新增一個區塊，拖入 `市場報告.pdf` 或 `會議紀要.docx`，
   示範**每個區塊的 AI 只看自己的檔案**，彼此互不干擾。
7. **展示模式**：點「▶ 展示模式」，隱藏所有編輯控制項、只保留圖表，適合向上匯報；
   單一圖表可用「⬇ PNG」匯出。

> 範例檔位於 [`backend/samples/`](backend/samples)：`營收.xlsx`、`市場報告.pdf`、`會議紀要.docx`。

---

## 6. 專案結構

```
exec-dashboard-studio/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI 進入點（CORS、lifespan init_db、掛載路由）
│   │   ├── config.py          # 設定（GOOGLE_API_KEY / LLM_MODEL 等）
│   │   ├── database.py        # SQLAlchemy engine/session、init_db
│   │   ├── models.py          # 5 張表（含 CASCADE 與索引）
│   │   ├── schemas.py         # Pydantic 請求/回應
│   │   ├── routers/           # dashboards / blocks / files / samples / chat(SSE)
│   │   ├── services/          # upload / parser(markitdown) / llm(google-genai) / chart / agent
│   │   └── repositories/repo.py  # 資料存取（區塊隔離閘門）
│   ├── samples/               # 範例檔（營收/市場/會議）
│   └── tests/                 # 28 個 pytest 測試
└── frontend/
    └── src/
        ├── api/               # REST client + SSE 封裝
        ├── store/             # Zustand
        └── components/        # DashboardCanvas / Block / FileDropzone / ChatPanel / ChartView
```

## 7. 備註
- 未設定 `GOOGLE_API_KEY` 時，上傳/解析/UI 皆可運作；但「對話出圖」會回傳友善的 SSE 錯誤事件（不會讓伺服器崩潰）。
- MVP 為單機/單人演示，未含帳號登入、雲端永久儲存等（見 PRD §6 非 MVP 範圍）。
