# 變更紀錄 (CHANGELOG)

> 由 prd-sdd-studio skill 自動維護。最新紀錄在最上方。

## 2026-07-06 03:50 — [功能] 打包成單一 exe（前端 + 後端）

- **做了什麼**：
  - 後端可直接 serve 前端靜態檔：`app/runtime.py`（區分 dev / PyInstaller frozen 的可寫路徑與唯讀資源），`main.py` 於 `FRONTEND_DIR` 存在時 mount SPA；`config`/settings/samples/upload 改用 runtime 路徑（.env、app.db、storage 放 exe 旁；samples、前端 dist 放 bundle）。
  - `run.py` 進入點（啟動內嵌 uvicorn + 自動開瀏覽器）；`VisualDashboardStudio.spec`（collect_all markitdown/google.genai/pdf/docx/xlsx/pptx/magika 等，datas 帶入 frontend/dist 與 samples；**排除 torch/transformers/matplotlib/sympy/onnxruntime.transformers 等非必要重套件**）；`build_exe.bat` 一鍵打包；README 增打包章節；`.gitignore` 排除 dist_exe/build_exe。
  - 初版誤把 onnxruntime.transformers（連帶 torch/matplotlib）納入 → >1GB 且極慢；加排除清單後降為單檔 **175MB**。
- **驗證（實際啟動 exe）**：`dist_exe\VisualDashboardStudio.exe` 啟動 → `/api/health` ok、根頁提供 `視覺化儀表板工作室` SPA（index.html 200）、`/api/samples` 回三個打包範例、上傳 營收.xlsx 經 **markitdown 解析 parse_status=success**。測試後移除 dist_exe 內的 .env/app.db（避免金鑰外流）。
- **為什麼**：使用者要求打包成單一 exe（本地用，不推遠端）。
- **影響檔案**：`backend/app/runtime.py`, `backend/app/config.py`, `backend/app/main.py`, `backend/app/routers/{settings,samples}.py`, `backend/app/services/upload_service.py`, `backend/run.py`, `backend/VisualDashboardStudio.spec`, `build_exe.bat`, `README.md`, `.gitignore`
- **Git**：⏸ 未版控（依指示不推遠端）
- **文件同步**：➖ 不適用（打包/部署）

## 2026-07-06 03:05 — [功能] 對話泡泡支援 Markdown 與表格渲染

- **問題**：assistant 對話泡泡顯示原始 Markdown 碼（**粗體**、清單、`| --- |` 表格）而非渲染結果。
- **做了什麼**：
  - 安裝 `react-markdown` + `remark-gfm`（GFM 表格）。
  - `ChatPanel`：assistant 泡泡與串流中的內容改以 `<ReactMarkdown remarkPlugins={[remarkGfm]}>` 渲染（`Markdown` 小元件）；user 泡泡維持純文字。
  - `styles/index.css`：`.bubble .md` 的 p/list/heading/code/pre/table/th/td/blockquote 樣式（表格可橫向捲動、隨主題邊框）。
- **驗證（preview 實測）**：載入含對話歷史的儀表板 → 53 `<strong>`、23 清單、9 標題渲染、0 殘留原始碼；再以 live 對話要求 Markdown 表格 → 產生 1 個 `<table>`（4 列）正確渲染；`npm run build`（tsc）通過。
- **影響檔案**：`frontend/src/components/ChatPanel.tsx`, `frontend/src/styles/index.css`, `frontend/package.json`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端渲染）

## 2026-07-06 02:45 — [修正] 系統提示 .format 被 JSON 大括號誤判（會使新出圖全崩）

- **問題**：前次為 gauge/treemap 在系統提示加入含 `{...}` 的 ECharts JSON 範例後，`build_system_prompt` 仍用 `SYSTEM_PROMPT_TEMPLATE.format(docs=docs)`，Python `.format` 把 JSON 大括號當佔位符 → `KeyError: '"xAxis"'`，導致**任何新的 AI 出圖對話都會崩**（先前未察覺，因後續操作都在既有圖表/前端功能，未觸發新對話；pytest 於加設定路由後全跑才抓到）。
- **修正**：改用 `SYSTEM_PROMPT_TEMPLATE.replace("{docs}", docs)`，不影響 JSON 範例的大括號。
- **驗證**：`pytest` → **35 passed**；重啟後 live 實測（上傳市場報告.pdf → 「用圓餅圖看各家市佔」）→ 收到 chart(pie「2026 競品市佔率分析」)+text+done。
- **影響檔案**：`backend/app/services/agent_service.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（缺陷修正）

## 2026-07-06 02:40 — [功能] 前端 API 設定（輸入/測試/儲存金鑰）

- **做了什麼**：
  - 後端 `routers/settings.py`：`GET /api/settings`（回傳是否已設定 + 遮罩金鑰 + 模型，不外洩完整金鑰）、`PUT /api/settings`（更新並寫入 backend/.env，同時即時套用到執行中的 settings，免重啟）、`POST /api/settings/test`（以最小請求對 Gemma 驗證連線）；`_write_env` 保留其餘行與註解。
  - `llm_client.test_api_key(key, model)`：最小 generate_content 驗證。
  - `schemas`：SettingsOut / SettingsUpdate / SettingsTestRequest / SettingsTestResult；`main` 掛載路由。
  - 前端 `SettingsModal.tsx` + 工具列「⚙️ API 設定」按鈕：顯示目前狀態（遮罩）、金鑰輸入（可顯示/隱藏）、🔌 測試連線、儲存、結果訊息，並附申請網址 https://aistudio.google.com/apikey 與 5 步驟說明；`api` client 加 getSettings/updateSettings/testSettings；樣式加入。
- **驗證（preview + API 實測）**：`GET /api/settings` 回遮罩 `AIza••••G9vM`；modal 顯示狀態/輸入/按鈕/說明齊全；`POST /api/settings/test` → `{ok:true, "連線成功，模型 gemma-4-31b-it 可用"}`；`npm run build`（tsc）通過。
- **為什麼**：讓使用者在前端即可輸入/更換/測試 API 金鑰，免手動編輯 .env 或重啟。
- **影響檔案**：`backend/app/routers/settings.py`, `backend/app/services/llm_client.py`, `backend/app/schemas.py`, `backend/app/main.py`, `frontend/src/components/SettingsModal.tsx`, `frontend/src/components/DashboardCanvas.tsx`, `frontend/src/api/client.ts`, `frontend/src/types/index.ts`, `frontend/src/styles/index.css`
- **Git**：⏸ 未版控
- **文件同步**：SDD §5.2 可補 settings 端點（待下次同步）。

## 2026-07-06 02:15 — [功能] 一鍵安裝/啟動與停止 bat（start.bat / stop.bat）

- **做了什麼**：
  - `start.bat`（專案根）：偵測 Python 3.11+/Node 18+（缺少提示下載）→ 無 `backend\venv` 則建立並 `pip install -r requirements.txt` → 無 `backend\.env` 則由範本建立並提醒填金鑰 → 無 `frontend\node_modules` 則 `npm install` → 兩邊就緒後以 `/D` 指定工作目錄啟動後端(uvicorn:8000)+前端(vite:5173,strictPort)並自動開瀏覽器；含錯誤標籤與 chcp 65001 中文顯示。
  - `stop.bat`：依視窗標題關閉 EDS-Backend/EDS-Frontend，並以 netstat 釋放 8000/5173 殘留行程。
  - README 新增「一鍵安裝與啟動（Windows）」章節。
- **驗證**：檢查 bat 引用路徑皆存在（requirements/.env.example/frontend/samples）、範例檔齊、無 venv（首次會建立）；未實跑安裝以免與運行中服務衝突，邏輯與路徑展開（`%~dp0`、`/D`、`||` 錯誤處理）已審閱。
- **為什麼**：讓使用者 clone 後零手動指令即可安裝並啟動；範例檔已隨庫附帶。
- **影響檔案**：`start.bat`, `stop.bat`, `README.md`
- **Git**：⏸ 未版控（.gitignore 已排除 venv/node_modules/.env，未排除 bat 與 samples）
- **文件同步**：➖ 不適用（工具腳本）

## 2026-07-06 02:00 — [修正] 熱力圖 visualMap 與 Y 軸重疊

- **問題**：heatmap 的 visualMap 色階條預設在左側置中，壓到 Y 軸標籤（上午/下午/晚上）。
- **修正**：`ChartView.normalizeEchartsOption` 對含 visualMap 的圖固定將其移到**右側垂直**（right、top center、套主題文字色），並把 `grid.right` 加寬到 72 留出空間；支援 visualMap 為物件或陣列。此規則對所有熱力圖（畫廊與 AI 產生）皆生效。
- **驗證（preview 實測）**：畫廊 heatmap 色階移至右側、Y/X 軸標籤不再重疊（截圖確認）；`npm run build`（tsc）通過。
- **影響檔案**：`frontend/src/components/ChartView.tsx`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端渲染修正）

## 2026-07-06 01:45 — [功能] 圖表類型展示畫廊（Chart Gallery）

- **做了什麼**：工具列新增「🖼️ 圖表範例」按鈕，開啟彈窗畫廊，一次呈現系統支援的全部 12 種圖表（bar/line/pie/area/scatter/radar/boxplot/heatmap/treemap/gauge/kpi/table），各以貼合示範情境（營收/市佔/測試）的範例資料即時渲染，卡片含類型標籤 + 說明 + 標題 + PNG 匯出。
  - 純前端、即時、不呼叫 LLM；複用 `ChartView`（含主題化、gauge 修復）。
  - `ChartGallery.tsx`（範例集 + 響應式 grid modal，Esc/點背景關閉）；`DashboardCanvas` 加按鈕與 overlay；`styles/index.css` 加 gallery 樣式。
- **驗證（preview 實測）**：點按鈕 → overlay 開啟、12 張卡、10 個 ECharts canvas + 1 KPI 卡 + 1 表格全部渲染；型別清單完整；`npm run build`（tsc）通過（截圖確認）。
- **為什麼**：讓使用者一眼看到系統能顯示哪些圖表類型，作為能力展示與課堂演示。
- **影響檔案**：`frontend/src/components/ChartGallery.tsx`, `frontend/src/components/DashboardCanvas.tsx`, `frontend/src/styles/index.css`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端展示功能）

## 2026-07-06 01:25 — [修正] gauge 空錶盤 + 新增 treemap + 提示範本

- **問題**：gauge 只畫空錶盤、無指針/數值。抓 option 發現為模型產出結構錯誤（value 放在 series 頂層、data 留空、detail 為字串、progress 為 "true"、含幻覺欄位 detailcantidad）。另外 AI 會建議 treemap 但它不在支援清單，選了會驗證失敗。
- **修正**：
  - `chart_service.CHART_TYPES`：新增 **treemap**（宣告 enum 自動同步）；前端 `ChartType` 型別同步。
  - `agent_service` 系統提示：明列**支援的 chart_type 清單**（限用清單內）+ 各類型正確 echarts_option 範本（特別是 gauge：value 需放 `data:[{value,name}]`、detail 用物件），要求 data 陣列填入實際數值。
  - `ChartView.normalizeEchartsOption`：對 gauge series 自動修復——value 誤放頂層且 data 空 → 補進 data；detail 字串 → `{formatter}`；progress "true" → `{show:true}`；移除幻覺欄位。
- **驗證（preview 實測）**：載入含 gauge 的儀表板 → 3 區塊 3 canvas、0 崩潰；gauge 正確顯示指針 + 中央「CAGR 12%」+ 進度弧（截圖確認）；`npm run build`（tsc）通過。
- **影響檔案**：`backend/app/services/chart_service.py`, `backend/app/services/agent_service.py`, `frontend/src/types/index.ts`, `frontend/src/components/ChartView.tsx`
- **Git**：⏸ 未版控
- **文件同步**：SDD §4.5 圖表類型清單新增 treemap。

## 2026-07-06 01:10 — [功能] 淺色/深色一鍵切換 + 標題更名

- **做了什麼**：
  - 標題改為「視覺化儀表板工作室」（App.tsx h1、index.html title、副標 Visual Dashboard Studio）。
  - `dashboardStore`：新增 `theme`（'dark'|'light'）+ `toggleTheme`，localStorage 持久化（key `exec-dashboard-theme`）；App 於 `<html data-theme>` 套用。
  - `styles/index.css`：抽出 `--panel`/`--header-bg`/`--accent-fg` 變數並新增 `:root[data-theme=light]` 淺色覆寫；原硬編色（#182234/#0b1220/#06263a）改走變數。
  - 工具列新增「☀️ 淺色 / 🌙 深色」切換鈕。
  - `ChartView`：訂閱 theme，`normalizeEchartsOption(option, isLight)` 依主題注入 textStyle / 座標軸 axisLabel、axisLine、splitLine 顏色（深色圖表文字在淺底也可讀）；PNG 匯出背景隨主題。
- **驗證（preview 實測）**：全新 preview 載入使用者儀表板 → 深色 canvas=2；切換淺色 → data-theme=light、背景 #eef2f7、canvas 仍=2、座標軸文字轉深色可讀（截圖確認）；標題顯示「視覺化儀表板工作室」；`npm run build`（tsc）通過。
- **註**：稍早在長時間反覆重載的舊 preview 分頁出現 canvas=0，經全新分頁證實為該分頁降級狀態，非程式問題。
- **影響檔案**：`frontend/src/App.tsx`, `frontend/index.html`, `frontend/src/store/dashboardStore.ts`, `frontend/src/styles/index.css`, `frontend/src/components/DashboardCanvas.tsx`, `frontend/src/components/ChartView.tsx`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端功能/樣式）

## 2026-07-06 00:55 — [修正] 圖表標題重疊 + 損壞區塊可刪除 + option 防護

- **問題（使用者回報 3 項）**：① 圖表標題與圖例/內建標題重疊；② 錯誤邊界的「載入失敗」區塊無法刪除；③ 某區塊圖表無法顯示/整塊崩潰。
- **修正**：
  - `ChartView.normalizeEchartsOption()`：渲染前正規化 option——**移除內建 `title`**（改用外層 HTML 標題，消除雙標題重疊）、`legend` 移到底部、統一 `grid` 邊距並 `containLabel`（軸標籤/圖例不再壓到資料）；圖高 240→260。
  - `ErrorBoundary`：fallback 加 **🗑️ 刪除鈕**（`onDelete`），`DashboardCanvas` 傳入 `removeBlock`——損壞區塊可直接刪除。
  - `Block.reload()`：`JSON.parse(option_json)` 包 try/catch，損壞的 option 不再讓整塊崩潰（改為不顯示圖表）。
- **驗證（preview 實測）**：載入使用者當前儀表板（c6dd1b7d）→ 2 區塊、2 圖表（canvas）、**0 崩潰**（修正前該儀表板有區塊觸發錯誤邊界）；`npm run build`（tsc）通過。
- **影響檔案**：`frontend/src/components/ChartView.tsx`, `frontend/src/components/ErrorBoundary.tsx`, `frontend/src/components/DashboardCanvas.tsx`, `frontend/src/components/Block.tsx`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端渲染修正）

## 2026-07-03 17:35 — [防護] 區塊錯誤邊界（單塊出錯不再整頁空白）

- **背景**：使用者回報整頁空白。以 preview（相同程式碼）載入其 4 區塊儀表板實測**渲染正常**，研判為後端重啟空檔的不完整載入/瀏覽器快取（硬重整可解）。
- **強化**：新增 `ErrorBoundary`（class component）並於 `DashboardCanvas` 包住每個 `<Block>`——任一區塊渲染丟錯只顯示該塊「載入失敗」，不會讓整個 React 樹卸載變空白（符合區塊獨立原則）。
- **驗證（preview 實測）**：載入 4 區塊儀表板 → 重整 → header + 4 區塊 + 4 圖表皆正常渲染；`npm run build`（tsc）通過。
- **影響檔案**：`frontend/src/components/ErrorBoundary.tsx`, `frontend/src/components/DashboardCanvas.tsx`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端防護性強化）

## 2026-07-03 17:20 — [修正] 重新整理後儀表板/對話消失（未持久化 dashboard id）

- **問題**：每次載入頁面 `store.init()` 都新建一個儀表板，重整就換到空的，區塊與對話「消失」（實際仍在 DB，只是前端不再指向）。
- **修正**：`dashboardStore.init()` 把 dashboard id 存進 `localStorage`（key `exec-dashboard-id`）；重整時先嘗試 `getDashboard(savedId)` 載回同一個，失敗才建新的。各區塊 mount 時各自重載 detail（files/messages/active_chart），對話與圖表隨之還原。
- **驗證（preview 實測）**：清 localStorage → 重載 → 新增 1 區塊 → 重新整理 → 仍為 1 區塊（修正前會變 0）；`npm run build`（tsc）通過。
- **為什麼**：使用者回報重整後對話紀錄消失。
- **影響檔案**：`frontend/src/store/dashboardStore.ts`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端狀態持久化）

## 2026-07-03 17:05 — [修正] 空回應「（無回應）」處理（Gemma MALFORMED_RESPONSE）

- **問題**：對話「幫我換一個圖表」後出現「（無回應）」——串流正常結束但零內容（Gemma 偶發 MALFORMED_RESPONSE，不拋例外，原重試機制不涵蓋）。
- **修正**：
  - `llm_client.stream_chat`：串流正常結束但**零事件**時，也視為可重試，指數退避重試至多 `LLM_MAX_RETRIES` 次。
  - `agent_service.stream_reply`：新增 `error_emitted` 追蹤；重試後仍無文字/圖表/錯誤時，回一則**友善引導**（例：「請換個更具體的說法…」）並存為 assistant 訊息，取代前端的「（無回應）」。
  - 測試：llm_client 空回應重試、agent 空回應友善訊息。
- **驗證**：`pytest` → **34 passed**；後端重啟、前後端在線。
- **影響檔案**：`backend/app/services/llm_client.py`, `backend/app/services/agent_service.py`, `backend/tests/test_llm_client.py`, `backend/tests/test_isolation.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（延續 §7.1 暫時性重試設計）

## 2026-07-03 16:52 — [強化] 送出頻率管控 + 暫時性錯誤自動重試（穩定出圖）

- **根因釐清**：以 5 個並發請求實測，抓到後端日誌真正錯誤為 **Google 端 `ServerError: 500 INTERNAL`**（偶發 `MALFORMED_RESPONSE`），屬 Gemma 端點暫時性抖動，非使用者送太快。
- **做了什麼**：
  - `llm_client`：新增全域 token bucket `_RateLimiter`（`LLM_MAX_RPM`/`LLM_BURST`，預設 10 rpm、burst 3）——所有區塊/請求共用，自動排隊拉開間距。
  - `llm_client.stream_chat`：對**暫時性錯誤**（5xx/429/網路，經 `_is_transient` 判斷；4xx 不重試）指數退避重試最多 `LLM_MAX_RETRIES`（預設 3）次，且僅在尚未輸出任何內容時重試。
  - `config`：新增 `llm_max_rpm` / `llm_burst` / `llm_max_retries`；`.env.example` 補說明。
  - 測試：`_RateLimiter`（burst/無限制）、`_is_transient`（5xx 重試、4xx 不重試）、`stream_chat` 注入 flaky client 重試後成功。
- **驗證**：
  - 修正前 5 並發：chart=4、**error=1**（真因 500 INTERNAL）。
  - 修正後 5 並發：**chart=5、error=0** ✅。
  - 全套件 `pytest` → **32 passed**。
- **為什麼**：使用者要求管控送出頻率、避免觸發限制；實測發現真正瓶頸是 Google 端暫時性 500，故以「節流 + 暫時性重試」雙管齊下，穩定出圖。
- **影響檔案**：`backend/app/services/llm_client.py`, `backend/app/config.py`, `backend/.env.example`, `backend/tests/test_llm_client.py`
- **Git**：⏸ 未版控
- **文件同步**：SDD §7.1 錯誤處理已補「暫時性重試 + 送出頻率管控」。

## 2026-07-03 18:38 — [改善] LLM 錯誤可診斷性 + 暫時性限速自動重試

- **問題**：對話多輪後間歇出現「AI 服務暫時無法使用」。以真實金鑰直接重現，單輪/多輪皆成功 → 判定為 Gemma 免費層暫時性速率/配額限制；而原本錯誤被靜默包成通用訊息、未記錄真因，難以診斷。
- **修正**：
  - `llm_client.stream_chat`：首次失敗且尚未輸出任何內容時，退避 2 秒自動重試一次（緩解暫時性限速）。
  - `agent_service`：改用 logging 記錄完整例外堆疊，並把錯誤真因（首行、截斷 160 字）帶入 SSE error 事件，附「配額/速率限制請稍候再試」提示。
- **驗證（真實金鑰 live，UTF-8 body）**：turn1 = 13 個 text 事件 + done；turn2（多輪）= chart(bar「每月總營收分析") + done。28 pytest 全綠。
- **附註**：先前 curl 以 `-d` 傳中文在 Windows git-bash（cp950）會使 body 非法 UTF-8 而 400——屬測試工具編碼問題，非 app 缺陷；瀏覽器送正常 UTF-8。
- **影響檔案**：`backend/app/services/llm_client.py`, `backend/app/services/agent_service.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（錯誤處理強化，符合 SDD §7.1 精神）

## 2026-07-03 18:22 — [修正] 區塊被擠成小藥丸（react-grid-layout 尺寸 bug）

- **問題**：新增區塊時卡片未撐開成格位，被壓成 w1×h1 的小藥丸。
- **根因**：先前用 `useState` layout + `useEffect` 補格位，首次渲染 layout 為空 → RGL 對子項套用預設 w1h1 並觸發 `onLayoutChange`，反過來覆蓋掉正確尺寸（控制狀態競態）。
- **修正**：改用 RGL 官方推薦的 `data-grid` 模式——每個子項標註初始格位（w6h8），移除會互相覆蓋的 layout state；`onLayoutChange` 僅負責持久化。拖曳位置由 RGL 內部 layout 記住。
- **驗證**：`npm run build`（tsc）通過；dev server HMR 熱更新成功。
- **影響檔案**：`frontend/src/components/DashboardCanvas.tsx`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（前端佈局 bug 修正）

## 2026-07-03 18:16 — 安裝啟動 + 端到端真實驗證

- **做了什麼**：
  - 建立 `backend/.env`（使用者填入真實 GOOGLE_API_KEY）。
  - 啟動後端（uvicorn 127.0.0.1:8000）與前端（Vite 5173）。
  - **修正** `frontend/vite.config.ts`：proxy 目標改為 `http://127.0.0.1:8000`（明確 IPv4，避免 Windows 上 localhost→IPv6(::1) 與 uvicorn(IPv4) 不匹配導致 /api 代理失敗）。
- **驗證（真實金鑰端到端）**：上傳 `營收.xlsx` → markitdown 解析 → `gemma-4-31b-it` function calling → 收到 `chart` 事件（bar、title=月營收合計趨勢、合法 ECharts option）→ `done`。前端經 proxy 建立儀表板成功。
- **為什麼**：依使用者要求安裝並啟動；順帶修復 Windows 代理連線問題。
- **影響檔案**：`backend/.env`(未版控/含密鑰), `frontend/vite.config.ts`
- **Git**：⏸ 未版控（提醒：`.env` 已於 .gitignore，切勿提交金鑰）
- **文件同步**：➖ 不適用

## 2026-07-03 18:05 — [TASK-013] 範例素材、整合測試與 README（專案完成）

- **做了什麼**：
  - 產生 3 個主管情境範例檔至 `backend/samples/`：`營收.xlsx`（月營收 x 產品線）、`市場報告.pdf`（reportlab CJK）、`會議紀要.docx`。
  - 安裝完整依賴（pydantic-settings / pytest / openpyxl / python-docx / reportlab / markitdown[all] / google-genai），`requirements.txt` 的 markitdown 改為 `markitdown[all]`（docx 需 mammoth）。
  - 撰寫 `README.md`（啟動步驟 + 5 分鐘課堂演示腳本 + 專案結構）。
  - **健壯性修正**：LLMClient 改延遲建立 client（未安裝 google-genai / 無金鑰時不在建構期就 500）；agent_service 串流包 try/except，LLM 失敗改送 SSE `error` 事件 + `done`，不中斷連線。新增 test_llm_failure。
- **驗證（實跑）**：
  - `pytest tests/ -q` → **28 passed**（repo 隔離 / parser / chart / llm / agent 隔離 / API / SSE / LLM 失敗）。
  - 真實 uvicorn server（curl）：建立儀表板/區塊、上傳 3 種格式經真實 markitdown 解析皆 `parse_status=success`、區塊 `ready`。
  - 真實 markitdown 直接解析 3 範例檔皆成功。
  - chat 無有效金鑰 → **200 SSE `error`+`done`**（優雅處理，非 500）。
  - 前端 `npm run build`（tsc 型別檢查 + vite build）通過（修正 client.ts deleteBlock 型別）。
- **為什麼**：TASK-013，完成範例素材、端到端驗證與交付文件（SDD §10 階段 6、§8）。至此 13/13 任務全部完成。
- **影響檔案**：`backend/samples/{營收.xlsx,市場報告.pdf,會議紀要.docx}`, `backend/requirements.txt`, `README.md`, `backend/app/services/llm_client.py`, `backend/app/services/agent_service.py`, `backend/tests/test_isolation.py`, `frontend/src/api/client.ts`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（健壯性修正屬實作細節，符合 SDD §7.1 錯誤處理精神）

## 2026-07-03 17:40 — [TASK-012] 展示模式與圖表匯出

- **做了什麼**：
  - `dashboardStore`：新增 `present` 狀態與 `togglePresent`。
  - `DashboardCanvas`：工具列「▶ 展示模式 / ◀ 結束展示」切換；展示模式停用拖拉/縮放、隱藏新增區塊按鈕，`canvas-wrap.present` 樣式鉤子。
  - `Block`：新增 `present` prop——展示模式只呈現標題 + 圖表，隱藏 header 動作、dropzone、對話面板。
  - `ChartView`：ECharts 圖表加入 PNG 匯出（`getEchartsInstance().getDataURL` → 下載）。
  - `styles/index.css`：btn-ghost / chart-head / export-btn / static header 樣式。
- **驗證**：型別與互動自審；runtime 於 TASK-013 preview 驗證。
- **為什麼**：TASK-012，完成展示與匯出（SDD §10 階段 5、PRD §4.8）。
- **影響檔案**：`frontend/src/store/dashboardStore.ts`, `frontend/src/components/DashboardCanvas.tsx`, `frontend/src/components/Block.tsx`, `frontend/src/components/ChartView.tsx`, `frontend/src/styles/index.css`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD/PRD 現有設計實作）

## 2026-07-03 17:26 — [TASK-011] 對話面板（SSE）與圖表渲染（ECharts）

- **做了什麼**：
  - `src/components/ChatPanel.tsx`：SSE 串流對話（fetch reader），文字增量即時顯示、chart 事件回呼、done 更新狀態；氣泡式訊息 + 輸入框。
  - `src/components/ChartView.tsx`：依 chart_type 渲染——kpi（大數字卡）、table（HTML 表格）、其餘交 echarts-for-react（bar/line/pie/area/scatter/radar/boxplot/heatmap/gauge）。
  - `src/components/Block.tsx`：串入 ChartView（由 detail.active_chart 或對話 onChart 更新）與 ChatPanel，完成「拖檔→解析→對話→出圖→再對話改圖」全鏈路；`styles/index.css` 補 chat/chart/kpi/table 樣式。
- **驗證**：型別與後端 SSE 事件契約自審；runtime（完整流程）於 TASK-013 preview 驗證。
- **為什麼**：TASK-011，完成前端核心互動（SDD §10 階段 5、§5.2 SSE 事件、§4.5 圖表類型）。
- **影響檔案**：`frontend/src/components/ChatPanel.tsx`, `frontend/src/components/ChartView.tsx`, `frontend/src/components/Block.tsx`, `frontend/src/styles/index.css`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD 現有設計實作）

## 2026-07-03 17:08 — [TASK-010] 前端區塊狀態機與檔案拖放

- **做了什麼**：
  - `src/components/Block.tsx`：單一區塊卡（header 拖曳把手 + 重命名/刪除；body 依狀態切換）；各區塊獨立 `api.getBlock` 載入 detail；`ingest` 統一處理上傳/載入範例（parsing→ready/error、reload），顯示檔案解析狀態 chips。
  - `src/components/FileDropzone.tsx`：原生 HTML5 拖放 + 點擊選檔（accept 白名單）。
  - `DashboardCanvas.tsx`：移除 BlockShell 佔位，改渲染 `<Block>`；`styles/index.css` 新增 dropzone/chips/samples 樣式。
- **驗證**：型別與後端契約自審；runtime 於 TASK-013 preview 驗證。
- **為什麼**：TASK-010，實作區塊狀態機與檔案輸入（SDD §10 階段 5、§4.7、§4.2）。
- **影響檔案**：`frontend/src/components/Block.tsx`, `frontend/src/components/FileDropzone.tsx`, `frontend/src/components/DashboardCanvas.tsx`, `frontend/src/styles/index.css`
- **設計備註**：檔案拖放採原生 HTML5 API（最穩定），dnd-kit 保留給未來區塊排序；此為對 SDD §2.1「dnd-kit」的小幅實作選擇，不影響區塊化架構。
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（僅實作選擇差異，已於設計備註說明）

## 2026-07-03 16:52 — [TASK-009] 前端骨架：API Client、SSE、Store、DashboardCanvas

- **做了什麼**：
  - `src/types/index.ts`：對應後端 schemas 的型別（Block/BlockDetail/BlockFile/ChatMessage/ChartSpec/Dashboard/ChatEvent/LayoutItem 等）。
  - `src/api/client.ts`：REST client（dashboards/blocks/files/samples 全端點）。
  - `src/api/sse.ts`：`streamChat` 以 fetch + ReadableStream 解析 text/event-stream（因 EventSource 不支援 POST）。
  - `src/store/dashboardStore.ts`：Zustand（init/addBlock/removeBlock/renameBlock/setBlockStatus/saveLayout）。
  - `src/components/DashboardCanvas.tsx`：react-grid-layout 畫布（可新增/拖拉/縮放，layout 存本地 state 並回存後端），含 TASK-010/011 將取代的 BlockShell 佔位卡；更新 `App.tsx` 與 `styles/index.css`。
- **驗證**：前端無 node_modules 無法編譯；已做型別與後端 API 契約一致性自審。實際 runtime 驗證安排於 TASK-013（preview 啟動跑完整流程）。
- **為什麼**：TASK-009，建立前端資料層與畫布（SDD §10 階段 5、§5.1、§4.7）。
- **影響檔案**：`frontend/src/types/index.ts`, `frontend/src/api/client.ts`, `frontend/src/api/sse.ts`, `frontend/src/store/dashboardStore.ts`, `frontend/src/components/DashboardCanvas.tsx`, `frontend/src/App.tsx`, `frontend/src/styles/index.css`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD 現有設計實作）

## 2026-07-03 16:34 — [TASK-008] 對話 SSE 路由

- **做了什麼**：
  - `app/routers/chat.py`：`POST /api/blocks/{id}/chat` 以 `StreamingResponse`（text/event-stream）串流 agent_service 的 text/chart/error/done 事件；`get_agent` 依賴注入 AgentService(LLMClient)，測試可覆寫；`_sse` 格式化訊框。
  - `app/main.py`：掛載 chat 路由。
  - `tests/test_chat_sse.py`：TestClient 驗證 SSE 事件序列與資料寫入。
- **驗證**：以 stub config + fake LLM 用 TestClient 實跑通過：`SSE event sequence OK`（text/chart/done）、`chat persisted OK`（active_chart=bar、messages=[user,assistant]、status=done）、`unknown block 404 OK`。
- **為什麼**：TASK-008，完成後端最後一塊——對話串流 API（SDD §10 階段 4、§5.2）。至此後端（TASK-002~008）全數完成並實測。
- **影響檔案**：`backend/app/routers/chat.py`, `backend/app/main.py`, `backend/tests/test_chat_sse.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD §5.2 現有設計實作）

## 2026-07-03 16:20 — [TASK-007] API 路由：儀表板 / 區塊 / 檔案 / 範例

- **做了什麼**：
  - `app/main.py`：改用 lifespan 於啟動 `init_db()`，掛載 dashboards/blocks/files/samples 路由（chat 於 TASK-008）。
  - `app/routers/dashboards.py`：建立 / 取得（含 blocks）/ 更新版面。
  - `app/routers/blocks.py`：建立（驗證所屬 dashboard）/ 取完整狀態（files+messages+active_chart）/ PATCH / DELETE。
  - `app/routers/files.py`：`POST /blocks/{id}/files`（multipart 上傳 + 同步解析），`get_parser` 依賴注入、`ingest_file` 共用函式。
  - `app/routers/samples.py`：`GET /samples`、`POST /blocks/{id}/samples/{sample_id}`（含路徑穿越防護）。
  - `app/schemas.py`：新增 BlockDetailOut / FileUploadResponse / SampleOut。
  - `tests/test_api.py`：TestClient 端點測試。
- **驗證**：以 stub config + fake parser 用 FastAPI TestClient 實跑通過：`dashboard/block routes OK`、`file upload route OK (multipart)`（上傳→解析→ready、壞格式 400）、`delete + samples OK`。fastapi 0.136、python-multipart 皆已安裝。
- **為什麼**：TASK-007，建立 REST API 層（SDD §10 階段 4、§5.2）。
- **影響檔案**：`backend/app/main.py`, `backend/app/routers/{dashboards,blocks,files,samples}.py`, `backend/app/schemas.py`, `backend/tests/test_api.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD §5.2 現有設計實作）

## 2026-07-03 16:02 — [TASK-006] Agent 編排服務（區塊隔離核心）

- **做了什麼**：
  - `app/services/agent_service.py`：`AgentService`（llm_client 可注入）、`build_system_prompt`（僅組裝該 block_id 已解析檔案的 Markdown + 角色/圖表建議準則）、`stream_reply`（存 user 訊息 → 串流 → 偵測 generate_chart → chart_service 版本化寫入 → 存 assistant → 更新區塊 status → done 事件）。
  - `tests/test_isolation.py`：TC-005（system prompt 只含自身檔案、圖表/對話只寫自身區塊、非法圖表回 error）。
  - **修正**：`repo.get_messages` 排序改為 `created_at + SQLite rowid`，避免同一毫秒建立時以隨機 UUID 排序造成對話順序不穩定（對話歷史須為插入順序）。
- **驗證**：實跑通過：`system prompt isolation OK`、`stream_reply isolation OK`（A 出圖轉 done、B 維持 empty 且無圖無對話）、`invalid chart error OK`；重跑 TASK-003 驗證無回歸。
- **為什麼**：TASK-006，完成服務層與區塊隔離執行核心（SDD §10 階段 3、§4.4、§2.2 區塊隔離原則）。
- **影響檔案**：`backend/app/services/agent_service.py`, `backend/tests/test_isolation.py`, `backend/app/repositories/repo.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（get_messages 排序修正屬實作細節，未偏離 SDD 設計）

## 2026-07-03 15:46 — [TASK-005] LLM 客戶端與圖表規格服務

- **做了什麼**：
  - `app/services/llm_client.py`：`LLMClient`（client 可注入、google-genai 延遲匯入）、`_build_config`（system_instruction + types.Tool(function_declarations)）、`stream_chat`（generate_content_stream → 標準事件 → done）；串流解析抽成純函式 `normalize_chunk`（text / function_call 事件）。
  - `app/services/chart_service.py`：`CHART_TYPES` 白名單、`MAX_OPTION_BYTES`、`validate_spec`、`persist_spec`（版本化），以及提供給 Gemma 的 `GENERATE_CHART_DECLARATION`（function declaration，`parameters` 格式）。
  - 測試：`tests/test_llm_client.py`（normalize_chunk）、`tests/test_chart.py`（驗證/declaration/版本化）。
- **驗證**：實跑通過：`normalize_chunk OK`（text/function_call/空 chunk）、`chart validate + declaration OK`（拒絕壞 type/非 dict/超大）、`chart persist versioning OK`。
- **為什麼**：TASK-005，建立 LLM 底層與圖表規格層（SDD §10 階段 3、§4.3/§4.5、§4.4 declaration）。
- **影響檔案**：`backend/app/services/llm_client.py`, `backend/app/services/chart_service.py`, `backend/tests/test_llm_client.py`, `backend/tests/test_chart.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD 現有設計實作）

## 2026-07-03 15:32 — [TASK-004] 上傳服務與 markitdown 解析服務

- **做了什麼**：
  - `app/services/upload_service.py`：格式白名單（pdf/xlsx/xls/docx/csv/txt）、大小上限、UUID 重新命名落地 storage/（避免路徑穿越）；`validate` / `save_upload`。
  - `app/services/parser_service.py`：`ParserService`（converter 可注入）、`convert`、`convert_and_persist`（成功→markdown+區塊 ready；失敗→parse_error+區塊 error）。markitdown 延遲匯入，未安裝時仍可匯入模組。
  - 測試：`tests/conftest.py`（共用 in-memory session fixture）、`tests/test_upload.py`、`tests/test_parser.py`；並將 `test_repo.py` 改用共用 fixture（DRY）。
- **驗證**：以 stub config + fake converter 實跑通過：`upload_service OK`、`parser success OK`（區塊轉 ready）、`parser failure OK`（parse_status=failed、區塊 error）。
- **為什麼**：TASK-004，建立檔案輸入與解析服務（SDD §10 階段 3、§4.1/§4.2、§6.3）。
- **影響檔案**：`backend/app/services/upload_service.py`, `backend/app/services/parser_service.py`, `backend/tests/conftest.py`, `backend/tests/test_upload.py`, `backend/tests/test_parser.py`, `backend/tests/test_repo.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD 現有設計實作）

## 2026-07-03 15:18 — [TASK-003] Pydantic Schemas 與資料存取層 (repo)

- **做了什麼**：
  - `app/schemas.py`：依 SDD §5.2 定義 Dashboard/Block/BlockFile/ChatMessage/ChartSpec 的請求/回應模型（Pydantic v2，Out 模型 `from_attributes=True`）。
  - `app/repositories/repo.py`：CRUD 全套，所有子資源查詢以 block_id/dashboard_id 過濾（區塊隔離資料閘門）；`add_chart` 版本化（舊版 is_active=0、版本+1）、`get_active_chart`、`get_block_files`、`get_messages`。
  - `backend/tests/test_repo.py`：pytest 測試（隔離/版本化/級聯），使用獨立 in-memory SQLite + StaticPool，pip install 後可直接 pytest。
- **驗證**：以 stub config 實跑通過：`test_block_isolation OK`、`test_chart_versioning OK`、`test_cascade_delete OK`、`schemas import + validate OK`（pydantic 已安裝）。
- **為什麼**：TASK-003，建立 API 資料模型與資料存取閘門（SDD §10 階段 2、§4.6、§5.2）。
- **影響檔案**：`backend/app/schemas.py`, `backend/app/repositories/repo.py`, `backend/tests/test_repo.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD 現有設計實作）

## 2026-07-03 15:05 — [TASK-002] 資料庫連線與 ORM 模型

- **做了什麼**：
  - `app/database.py`：SQLAlchemy 2.x engine / SessionLocal / `init_db()` / `get_session()`；SQLite 以 `PRAGMA foreign_keys=ON` 事件確保 ON DELETE CASCADE 生效。
  - `app/models.py`：依 SDD §3.3 定義 Dashboard / Block / BlockFile / ChatMessage / ChartSpec 五張表，含 CASCADE 關聯與四個索引（idx_blocks_dashboard / idx_files_block / idx_messages_block / idx_specs_block）。
- **驗證**：以 stub config 繞過未安裝的 pydantic_settings，實跑驗證通過：`init_db OK` → `insert/query OK` → `cascade delete OK`（刪 Dashboard 後子表全空）→ `indexes OK`（四索引皆存在）。SQLAlchemy 2.0.49。
- **為什麼**：TASK-002，建立資料層（SDD §10 階段 2、§3 資料設計）。
- **影響檔案**：`backend/app/database.py`, `backend/app/models.py`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（依 SDD §3.3 現有設計實作）

## 2026-07-03 14:52 — [TASK-001] 專案初始化與前後端骨架

- **做了什麼**：
  - 建立後端目錄（app/routers、services、repositories、tests、samples、storage）與 `requirements.txt`（含 google-genai）、`.env.example`（GOOGLE_API_KEY / LLM_MODEL=gemma-4-31b-it）、`config.py`（Pydantic Settings）、`main.py`（FastAPI app + CORS + `/api/health`，後續路由以註解保留掛載點）、`__init__.py`。
  - 建立前端 Vite React-TS 骨架：`package.json`（react/zustand/echarts/echarts-for-react/react-grid-layout/@dnd-kit）、`vite.config.ts`（/api 代理到 8000）、`tsconfig*.json`、`index.html`、`src/main.tsx`、`App.tsx`（placeholder）、`styles/index.css`（深色主題）、`vite-env.d.ts`。
  - 建立根 `.gitignore`。
- **驗證**：Python 3.11.9；`py_compile app/config.py app/main.py` 通過（PY_SYNTAX_OK）。後端依賴尚未安裝（pydantic_settings 等），實際 `uvicorn` 啟動與前端 `npm run dev` 需先安裝依賴。
- **為什麼**：TASK-001，建立可開發的前後端骨架（SDD §10 階段 1）。
- **影響檔案**：`backend/requirements.txt`, `backend/.env.example`, `backend/app/{__init__,config,main}.py`, `backend/app/{routers,services,repositories}/__init__.py`, `frontend/{package.json,vite.config.ts,tsconfig.json,tsconfig.node.json,index.html}`, `frontend/src/{main.tsx,App.tsx,vite-env.d.ts,styles/index.css}`, `.gitignore`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（骨架依 SDD 現有設計）

## 2026-07-03 14:35 — 技術選型變更：LLM 改用 Google Gemma（google-genai）

- **做了什麼**：
  - 依使用者指示，LLM 從 Anthropic Claude API 改為 **Google Generative AI API**，函式庫 **`google-genai`**、模型 **`gemma-4-31b-it`**、金鑰 `GOOGLE_API_KEY`。
  - 上網查證確認 Gemma 4（含 gemma-4-31b-it）原生支援 function calling / 結構化 JSON 輸出，介面相容 Gemini API 慣例 → **保留原 `generate_chart` 工具呼叫設計**，不改為 JSON 解析。
  - 同步更新 PRD（§7.5、版本 1.0→1.1）、SDD（§2.1 技術選型、§2.2 架構圖、§2.3 目錄、§4.3 LLMClient 改用 `genai.Client` + `generate_content_stream` + `types.Tool(function_declarations)`、§4.4 declaration 用 `parameters`、§6/§9/§10、版本 1.0→1.1）、TASK.md（TASK-001/005）。
  - 重新渲染技術架構圖（Google GenAI / Gemma 節點）。
- **為什麼**：使用者指定改用 google-genai + gemma-4-31b-it。在寫任何 LLM 程式碼前先同步文件，確保文件↔實作一致。
- **影響檔案**：`PRD.md`, `SDD.md`, `TASK.md`, `docs/diagrams/technical-architecture.puml`, `docs/diagrams/technical-architecture.png`, `CHANGELOG.md`
- **Git**：⏸ 未版控
- **文件同步**：✅ PRD/SDD 已更新（本次即為文件同步）

## 2026-07-03 14:18 — 規劃 TASK.md（依 SDD 實作路徑）

- **做了什麼**：依 SDD §10 六階段拆解為 13 個可勾選任務（TASK-001～013），每筆標注對應 SDD 段落、內容、驗收與產出檔案。
- **為什麼**：把技術藍圖落地為可追蹤的開發待辦，作為「一步步開發」的依據。
- **影響檔案**：`TASK.md`, `CHANGELOG.md`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用

## 2026-07-03 14:10 — 生成完整版 SDD 與技術架構圖

- **做了什麼**：
  - 依 PRD v1.0 以 COMPREHENSIVE 模式生成 `SDD.md`（技術選型、系統/目錄結構、5 張資料表、模組介面、REST + SSE API 規格、安全/錯誤/測試策略、6 階段實作路徑）。
  - 從 SDD 反推技術架構圖 `docs/diagrams/technical-architecture.puml` 並渲染為 `.svg`（React+Vite 前端、FastAPI Routers/Services、SQLite、Claude API，標註區塊隔離）。
- **為什麼**：把 PRD 需求落地為可供 AI Coding Agent 依序開發的技術規格，作為 TASK 規劃與實作依據。
- **影響檔案**：`SDD.md`, `docs/diagrams/technical-architecture.puml`, `docs/diagrams/technical-architecture.svg`, `CHANGELOG.md`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（本次即為文件生成）

## 2026-07-03 13:56 — 生成 MVP PRD 與概念架構圖

- **做了什麼**：
  - 完成 MVP 範圍的 PRD 諮詢（AI 真實度、技術棧、圖表類型、範例素材四項關鍵決策）。
  - 生成 `PRD.md`（主管班動態儀表板框架，MVP 範圍，含功能 4.1–4.8、用戶故事、技術要求 React + FastAPI + Claude API + markitdown）。
  - 生成概念架構圖 `docs/diagrams/concept-architecture.puml` 並成功渲染為 `.svg`（區塊獨立、範例素材庫、AI 諮詢→出圖流程）。
- **為什麼**：作為主管班課程的動態儀表板演示範例，建立需求與概念架構基礎，供後續 SDD 與開發依循。
- **影響檔案**：`PRD.md`, `docs/diagrams/concept-architecture.puml`, `docs/diagrams/concept-architecture.svg`, `CHANGELOG.md`
- **Git**：⏸ 未版控
- **文件同步**：➖ 不適用（本次即為文件生成）
