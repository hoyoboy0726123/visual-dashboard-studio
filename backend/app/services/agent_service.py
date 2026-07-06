"""Agent 編排服務（對應 SDD §4.4）——區塊隔離的執行核心。

針對「單一區塊」組裝上下文、驅動對話、把模型的 generate_chart 呼叫轉為 ChartSpec。
所有資料存取一律以 block_id 過濾（透過 repo），確保區塊間互不污染。
"""
import json
import logging
from collections.abc import Iterator

from app import models
from app.repositories import repo
from app.services import chart_service

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_TEMPLATE = """你是「這個區塊」的專屬資料視覺化助理，只負責下方提供的檔案，\
不得參考或臆測其他區塊的資料。

你的任務：
1. 讀懂下方檔案內容，主動提出 2-3 個「可演示的圖表」建議，並簡述每個建議的理由與適用維度。
2. 透過一問一答，釐清使用者想看的維度、時間範圍、比較對象、單位等。
3. 當使用者確認需求後，呼叫 generate_chart 工具，輸出可直接於前端 ECharts 渲染的圖表規格。
4. 使用者要求修改圖表時，依其描述重新呼叫 generate_chart 產生新版本。

## 支援的 chart_type（只能用這些，勿建議或使用清單外類型）
bar, line, pie, area, scatter, radar, boxplot, heatmap, treemap, gauge, kpi, table

## echarts_option 結構規則（務必正確填入實際數據，data 陣列不可為空）
- **一般圖（bar/line/pie/area/scatter/radar/boxplot/heatmap/treemap）**：輸出標準 ECharts option，series[].data 必須放入從檔案讀到的實際數值。
  - 例（bar）：{"xAxis":{"type":"category","data":["A","B"]},"yAxis":{"type":"value"},"series":[{"type":"bar","data":[120,200]}]}
  - 例（pie）：{"series":[{"type":"pie","data":[{"name":"甲","value":28},{"name":"乙","value":24}]}]}
  - 例（treemap）：{"series":[{"type":"treemap","data":[{"name":"甲","value":28},{"name":"乙","value":24}]}]}
- **gauge（儀表盤）**：數值一定要放在 series[].data 裡，格式如下，勿把 value 放在 series 頂層、data 勿留空：
  {"series":[{"type":"gauge","min":0,"max":100,"data":[{"value":12,"name":"CAGR"}],"detail":{"formatter":"{value}%"}}]}
- **kpi**：echarts_option 用約定結構 {"value":12,"label":"年複合成長率","unit":"%","delta":3}
- **table**：echarts_option 用約定結構 {"columns":["項目","數值"],"rows":[["市場規模","320億"],["成長率","12%"]]}

全程使用繁體中文、口吻專業精簡。

===== 本區塊檔案內容（Markdown） =====
{docs}
===================================="""


class AgentService:
    """單一區塊的對話 Agent 編排。llm_client 可注入以利測試。"""

    def __init__(self, llm_client) -> None:  # noqa: ANN001
        self._llm = llm_client

    def build_system_prompt(self, block_id: str, session) -> str:  # noqa: ANN001
        """僅組裝『該 block_id』所有已解析檔案的 Markdown。"""
        files = repo.get_block_files(session, block_id)
        sections = [
            f"## 檔案：{f.filename}\n\n{f.markdown_content}"
            for f in files
            if f.markdown_content
        ]
        docs = "\n\n---\n\n".join(sections) if sections else "（尚無已解析的檔案內容）"
        # 用 replace 而非 .format：提示中含 JSON 範例的大括號，.format 會誤判為佔位符
        return SYSTEM_PROMPT_TEMPLATE.replace("{docs}", docs)

    @staticmethod
    def _to_contents(messages: list[models.ChatMessage]) -> list[dict]:
        """把該區塊對話歷史轉為 google-genai contents（role: user/model）。"""
        contents: list[dict] = []
        for m in messages:
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.content}]})
        return contents

    def stream_reply(self, block_id: str, user_msg: str, session) -> Iterator[dict]:  # noqa: ANN001
        """存使用者訊息 → 串流模型回應 → 偵測 generate_chart → 寫 ChartSpec。

        逐一 yield 標準 SSE 事件：text / chart / error / done。
        """
        repo.add_message(session, block_id, "user", user_msg)
        system = self.build_system_prompt(block_id, session)
        contents = self._to_contents(repo.get_messages(session, block_id))

        assistant_text: list[str] = []
        chart_created = False
        chart_title: str | None = None
        error_emitted = False

        try:
            for event in self._llm.stream_chat(
                system, contents, tools=[chart_service.GENERATE_CHART_DECLARATION]
            ):
                etype = event.get("type")
                if etype == "text":
                    assistant_text.append(event.get("delta", ""))
                    yield event
                elif etype == "function_call" and event.get("name") == "generate_chart":
                    args = event.get("args") or {}
                    try:
                        spec = chart_service.persist_spec(
                            session,
                            block_id,
                            chart_type=args.get("chart_type"),
                            option=args.get("echarts_option") or {},
                            title=args.get("title"),
                        )
                        chart_created = True
                        chart_title = spec.title
                        yield {
                            "type": "chart",
                            "chart_type": spec.chart_type,
                            "version": spec.version,
                            "title": spec.title,
                            "option": json.loads(spec.option_json),
                        }
                    except chart_service.ChartSpecError as e:
                        error_emitted = True
                        yield {"type": "error", "detail": str(e)}
        except Exception as e:  # noqa: BLE001  LLM 失敗（缺套件/金鑰/配額/網路）不應中斷連線
            logger.exception("LLM 串流失敗 (block=%s)", block_id)
            error_emitted = True
            first_line = (str(e).strip().splitlines() or [""])[0]
            reason = first_line[:160] if first_line else type(e).__name__
            yield {
                "type": "error",
                "detail": f"AI 服務暫時無法使用：{reason}（若為配額/速率限制，請稍候再試）",
            }

        text = "".join(assistant_text).strip()
        # 關鍵：每個回合都要留下一則 assistant 訊息，維持 user/model 交替，
        # 否則「圖表-only 回合」會讓後續對話變成連續 user 回合而觸發 Gemma 空回應。
        if not text:
            if chart_created:
                suffix = f"：{chart_title}" if chart_title else ""
                text = f"已為你生成圖表{suffix}。需要調整可再告訴我，例如「換成折線圖」。"
                yield {"type": "text", "delta": text}
            elif error_emitted:
                text = "（AI 暫時無法回應，請稍候再試）"  # 已另送 error 事件，此處僅保留對話結構
            else:
                text = "這次沒有產生內容，請換個更具體的說法再試一次，例如「換成折線圖」「改成圓餅圖看產品占比」。"
                yield {"type": "text", "delta": text}

        repo.add_message(session, block_id, "assistant", text)
        if chart_created:
            repo.update_block(session, block_id, status="done")

        block = repo.get_block(session, block_id)
        yield {"type": "done", "block_status": block.status if block else "error"}
