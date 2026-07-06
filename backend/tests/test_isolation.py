"""TC-005 區塊隔離測試（TASK-006）。

驗證：Agent 上下文只含該區塊檔案；stream_reply 產生的圖表/對話只寫入該區塊，
其他區塊完全不受影響。以 fake LLMClient 捕捉傳入的 system prompt 並回放事件。
"""
from app.repositories import repo
from app.services.agent_service import AgentService


class FakeLLM:
    """回放預設事件，並記錄最後一次收到的 system / contents。"""

    def __init__(self, events):
        self._events = events
        self.last_system = None
        self.last_contents = None

    def stream_chat(self, system, contents, tools=None, max_output_tokens=4096):
        self.last_system = system
        self.last_contents = contents
        yield from self._events


def _seed_two_blocks(session):
    d = repo.create_dashboard(session, "dash")
    a = repo.create_block(session, d.id, "營收區塊")
    b = repo.create_block(session, d.id, "市場區塊")
    fa = repo.add_file(session, a.id, filename="營收.xlsx", filetype="xlsx", storage_path="/a")
    fb = repo.add_file(session, b.id, filename="市場.pdf", filetype="pdf", storage_path="/b")
    repo.update_file_parse(session, fa.id, markdown_content="APPLE_REVENUE", parse_status="success")
    repo.update_file_parse(session, fb.id, markdown_content="BANANA_MARKET", parse_status="success")
    return a, b


def test_system_prompt_only_contains_own_files(session):
    a, b = _seed_two_blocks(session)
    svc = AgentService(FakeLLM([]))
    prompt_a = svc.build_system_prompt(a.id, session)
    assert "APPLE_REVENUE" in prompt_a
    assert "BANANA_MARKET" not in prompt_a  # 不含其他區塊資料


def test_stream_reply_writes_only_to_own_block(session):
    a, b = _seed_two_blocks(session)
    fake = FakeLLM(
        [
            {"type": "text", "delta": "建議用長條圖看月營收。"},
            {
                "type": "function_call",
                "name": "generate_chart",
                "args": {"chart_type": "bar", "echarts_option": {"series": [{"type": "bar"}]}},
            },
        ]
    )
    svc = AgentService(fake)
    events = list(svc.stream_reply(a.id, "幫我畫圖", session))

    types_seen = [e["type"] for e in events]
    assert "text" in types_seen
    assert "chart" in types_seen
    assert types_seen[-1] == "done"

    # fake 收到的 system prompt 僅含 A 的資料
    assert "APPLE_REVENUE" in fake.last_system
    assert "BANANA_MARKET" not in fake.last_system

    # 圖表與對話只寫入 A
    assert repo.get_active_chart(session, a.id) is not None
    assert repo.get_active_chart(session, b.id) is None
    a_msgs = repo.get_messages(session, a.id)
    assert [m.role for m in a_msgs] == ["user", "assistant"]
    assert repo.get_messages(session, b.id) == []

    # A 出圖後轉 done；B 狀態不變（empty）
    assert repo.get_block(session, a.id).status == "done"
    assert repo.get_block(session, b.id).status == "empty"


def test_chart_only_turn_saves_assistant_message(session):
    """圖表-only 回合（無文字）也要存 assistant 訊息，維持 user/model 交替。"""
    a, _ = _seed_two_blocks(session)
    fake = FakeLLM(
        [
            {
                "type": "function_call",
                "name": "generate_chart",
                "args": {"chart_type": "bar", "echarts_option": {"series": [{"type": "bar"}]}, "title": "月營收"},
            },
        ]
    )
    events = list(AgentService(fake).stream_reply(a.id, "畫長條圖", session))
    assert any(e["type"] == "chart" for e in events)
    msgs = repo.get_messages(session, a.id)
    assert [m.role for m in msgs] == ["user", "assistant"]
    assert "圖表" in msgs[1].content  # 確認訊息


class BoomLLM:
    """模擬 LLM 於串流時失敗（缺套件/金鑰/網路）。"""

    def stream_chat(self, *_a, **_k):
        raise RuntimeError("no api key")
        yield  # 使其為 generator，raise 於首次迭代時觸發


def test_llm_failure_yields_error_and_done(session):
    a, _ = _seed_two_blocks(session)
    events = list(AgentService(BoomLLM()).stream_reply(a.id, "畫圖", session))
    types_seen = [e["type"] for e in events]
    assert "error" in types_seen
    assert types_seen[-1] == "done"  # 仍以 done 收尾，不中斷連線
    assert repo.get_active_chart(session, a.id) is None
    # 維持 user/model 交替：仍保留一則 assistant 佔位訊息（避免後續回合對話結構錯亂）
    assert [m.role for m in repo.get_messages(session, a.id)] == ["user", "assistant"]


class EmptyLLM:
    """模擬 LLM 回應零內容（重試後仍空）。"""

    def stream_chat(self, *_a, **_k):
        return
        yield  # generator，但不產出任何事件


def test_empty_response_yields_friendly_message(session):
    a, _ = _seed_two_blocks(session)
    events = list(AgentService(EmptyLLM()).stream_reply(a.id, "幫我換一個圖表", session))
    text_events = [e for e in events if e["type"] == "text"]
    assert text_events, "應回一則友善引導文字，而非完全無回應"
    assert events[-1]["type"] == "done"
    # 友善訊息已存為 assistant 訊息
    assert [m.role for m in repo.get_messages(session, a.id)] == ["user", "assistant"]


def test_invalid_chart_yields_error_event(session):
    a, _ = _seed_two_blocks(session)
    fake = FakeLLM(
        [
            {
                "type": "function_call",
                "name": "generate_chart",
                "args": {"chart_type": "pie3d", "echarts_option": {}},  # 不支援的 type
            },
        ]
    )
    svc = AgentService(fake)
    events = list(svc.stream_reply(a.id, "畫圖", session))
    assert any(e["type"] == "error" for e in events)
    assert repo.get_active_chart(session, a.id) is None  # 未寫入
