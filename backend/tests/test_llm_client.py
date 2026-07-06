"""llm_client 單元測試（TASK-005）：純解析函式 normalize_chunk。

不需安裝 google-genai：以 SimpleNamespace 模擬串流 chunk。
"""
import types

from app.services.llm_client import normalize_chunk


def _chunk(text=None, function_call=None):
    """組出類似 google-genai 串流 chunk 的物件。"""
    parts = []
    if function_call is not None:
        parts.append(types.SimpleNamespace(function_call=function_call))
    cand = types.SimpleNamespace(content=types.SimpleNamespace(parts=parts))
    ns = types.SimpleNamespace(text=text, candidates=[cand])
    return ns


def test_text_chunk():
    events = normalize_chunk(_chunk(text="我建議用長條圖"))
    assert events == [{"type": "text", "delta": "我建議用長條圖"}]


def test_function_call_chunk():
    fc = types.SimpleNamespace(
        name="generate_chart", args={"chart_type": "bar", "echarts_option": {"series": []}}
    )
    events = normalize_chunk(_chunk(function_call=fc))
    assert len(events) == 1
    ev = events[0]
    assert ev["type"] == "function_call"
    assert ev["name"] == "generate_chart"
    assert ev["args"]["chart_type"] == "bar"


def test_empty_chunk():
    assert normalize_chunk(_chunk()) == []


def test_rate_limiter_burst_then_paces():
    import time

    from app.services.llm_client import _RateLimiter

    rl = _RateLimiter(rate_per_min=6000, burst=2)  # 100 tokens/秒
    t = time.monotonic()
    rl.acquire()
    rl.acquire()
    assert time.monotonic() - t < 0.3  # burst 內立即通過
    rl.acquire()  # 需補充約 0.01s
    assert time.monotonic() - t < 1.0


def test_rate_limiter_unlimited_when_zero():
    from app.services.llm_client import _RateLimiter

    rl = _RateLimiter(rate_per_min=0, burst=1)
    rl.acquire()
    rl.acquire()  # 不限制時不阻塞


def test_is_transient_classification():
    from app.services.llm_client import _is_transient

    e500 = RuntimeError("boom")
    e500.code = 500
    e400 = RuntimeError("bad")
    e400.code = 400
    assert _is_transient(e500) is True
    assert _is_transient(RuntimeError("network")) is True  # 無 code → 視為暫時性
    assert _is_transient(e400) is False  # 4xx 用戶端錯誤不重試


def test_stream_chat_retries_transient_then_succeeds():
    """注入會先丟 500、再成功的 fake client，驗證重試後成功。"""
    import pytest

    pytest.importorskip("google.genai")
    from app.services.llm_client import LLMClient

    class _FlakyClient:
        def __init__(self, fail_times):
            self.calls = 0
            self.fail_times = fail_times
            self.models = self

        def generate_content_stream(self, model, contents, config):
            self.calls += 1
            if self.calls <= self.fail_times:
                err = RuntimeError("500 INTERNAL")
                err.code = 500
                raise err

            def _gen():
                yield types.SimpleNamespace(text="完成", candidates=[])

            return _gen()

    flaky = _FlakyClient(fail_times=1)
    client = LLMClient(client=flaky)
    events = list(client.stream_chat("sys", [{"role": "user", "parts": [{"text": "hi"}]}]))
    assert flaky.calls == 2  # 失敗一次後重試成功
    assert {"type": "text", "delta": "完成"} in events
    assert events[-1] == {"type": "done"}


def test_stream_chat_retries_empty_response():
    """空回應（MALFORMED_RESPONSE）也應退避重試。"""
    import pytest

    pytest.importorskip("google.genai")
    from app.services.llm_client import LLMClient

    class _EmptyThenOk:
        def __init__(self):
            self.calls = 0
            self.models = self

        def generate_content_stream(self, model, contents, config):
            self.calls += 1
            if self.calls == 1:

                def _empty():
                    yield types.SimpleNamespace(text=None, candidates=[])  # 零內容

                return _empty()

            def _ok():
                yield types.SimpleNamespace(text="ok", candidates=[])

            return _ok()

    c = _EmptyThenOk()
    events = list(LLMClient(client=c).stream_chat("sys", [{"role": "user", "parts": [{"text": "hi"}]}]))
    assert c.calls == 2  # 空回應後重試
    assert {"type": "text", "delta": "ok"} in events


def test_text_property_raises_is_tolerated():
    class Weird:
        @property
        def text(self):
            raise ValueError("no text parts")

        candidates: list = []

    assert normalize_chunk(Weird()) == []
