"""圖表規格服務（對應 SDD §4.5）：驗證 / 正規化 / 版本化寫入 Chart Spec。

同時提供給 Agent 使用的 `generate_chart` function declaration。
"""
import json

from app import models
from app.repositories import repo

CHART_TYPES = {
    "bar",
    "line",
    "pie",
    "area",
    "scatter",
    "radar",
    "boxplot",
    "heatmap",
    "treemap",
    "kpi",
    "gauge",
    "table",
}

# option JSON 序列化後的大小上限（bytes），避免超大 payload
MAX_OPTION_BYTES = 200_000

# 提供給 google-genai 的 function declaration（SDD §4.4）
GENERATE_CHART_DECLARATION = {
    "name": "generate_chart",
    "description": "在使用者確認需求後，產生要在區塊內渲染的圖表規格",
    "parameters": {
        "type": "object",
        "properties": {
            "chart_type": {"type": "string", "enum": sorted(CHART_TYPES)},
            "title": {"type": "string"},
            "echarts_option": {
                "type": "object",
                "description": "可直接餵給 ECharts 的 option；kpi/table 則用約定結構",
            },
        },
        "required": ["chart_type", "echarts_option"],
    },
}


class ChartSpecError(Exception):
    """Chart Spec 驗證失敗。"""


def validate_spec(chart_type: str, option: dict) -> dict:
    """驗證並回傳正規化 option。"""
    if chart_type not in CHART_TYPES:
        raise ChartSpecError(f"不支援的 chart_type：{chart_type}")
    if not isinstance(option, dict):
        raise ChartSpecError("echarts_option 必須是物件（dict）")
    serialized = json.dumps(option, ensure_ascii=False)
    if len(serialized.encode("utf-8")) > MAX_OPTION_BYTES:
        raise ChartSpecError(f"echarts_option 過大（上限 {MAX_OPTION_BYTES} bytes）")
    return option


def persist_spec(
    session,  # noqa: ANN001
    block_id: str,
    chart_type: str,
    option: dict,
    title: str | None = None,
) -> models.ChartSpec:
    """驗證後版本化寫入（舊版 is_active=0、版本+1）。"""
    validated = validate_spec(chart_type, option)
    return repo.add_chart(
        session,
        block_id,
        chart_type=chart_type,
        option_json=json.dumps(validated, ensure_ascii=False),
        title=title,
    )
