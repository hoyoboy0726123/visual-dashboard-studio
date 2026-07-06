"""LLM 客戶端（對應 SDD §4.3）：封裝 google-genai 對 Gemma 的串流呼叫。

- client 可注入，方便在未安裝 google-genai 的環境以 fake 驗證。
- 串流 chunk → 標準事件 dict 的解析抽成純函式 `normalize_chunk`，便於單元測試。
"""
import threading
import time
from collections.abc import Iterator

from app.config import settings


class LLMError(Exception):
    """LLM API 呼叫失敗（金鑰無效、逾時、速率限制等）。"""


class _RateLimiter:
    """執行緒安全的 token bucket：把 LLM 呼叫頻率壓在設定上限之下。

    acquire() 會 sleep 直到有可用 token，藉此「排隊、拉開間距」，
    使送往 Gemma 的請求穩定低於免費層速率限制，避免觸發 429。
    """

    def __init__(self, rate_per_min: float, burst: int) -> None:
        self._refill_per_sec = rate_per_min / 60.0  # 每秒補充的 token 數
        self._capacity = max(1, burst)
        self._tokens = float(self._capacity)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        if self._refill_per_sec <= 0:  # 不限制
            return
        while True:
            with self._lock:
                now = time.monotonic()
                self._tokens = min(
                    self._capacity, self._tokens + (now - self._last) * self._refill_per_sec
                )
                self._last = now
                if self._tokens >= 1:
                    self._tokens -= 1
                    return
                wait = (1 - self._tokens) / self._refill_per_sec
            time.sleep(min(wait, 1.0))  # 在鎖外等待，不阻塞其他執行緒計算


# 全域單例：整個後端共用，涵蓋所有區塊/請求
_rate_limiter = _RateLimiter(settings.llm_max_rpm, settings.llm_burst)


def test_api_key(api_key: str, model: str) -> tuple[bool, str]:
    """以最小請求驗證金鑰/模型是否可用，回傳 (成功?, 說明)。"""
    if not api_key or api_key == "your-google-api-key-here":
        return False, "尚未提供有效的 API 金鑰"
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        client.models.generate_content(
            model=model,
            contents="ping",
            config=types.GenerateContentConfig(max_output_tokens=5),
        )
        return True, f"連線成功，模型 {model} 可用"
    except Exception as e:  # noqa: BLE001
        first = (str(e).strip().splitlines() or [""])[0][:200]
        return False, first or type(e).__name__


def _is_transient(exc: Exception) -> bool:
    """判斷是否為可重試的暫時性錯誤（5xx / 429 / 網路）。4xx 用戶端錯誤不重試。"""
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code is None:
        return True  # 網路/未知 → 視為可重試
    return code in (408, 409, 429, 500, 502, 503, 504)


def normalize_chunk(chunk) -> list[dict]:  # noqa: ANN001
    """把 google-genai 串流 chunk 轉為標準事件清單。

    事件格式：
    - {"type": "text", "delta": str}
    - {"type": "function_call", "name": str, "args": dict}
    """
    events: list[dict] = []

    # 文字增量（chunk.text 於「僅 function_call」時可能拋錯，故 try）
    try:
        text = chunk.text
    except Exception:  # noqa: BLE001
        text = None
    if text:
        events.append({"type": "text", "delta": text})

    # function call（掃描 candidates → content.parts → part.function_call）
    for cand in getattr(chunk, "candidates", None) or []:
        content = getattr(cand, "content", None)
        parts = (getattr(content, "parts", None) or []) if content is not None else []
        for part in parts:
            fc = getattr(part, "function_call", None)
            if fc is not None:
                events.append(
                    {
                        "type": "function_call",
                        "name": getattr(fc, "name", None),
                        "args": dict(getattr(fc, "args", {}) or {}),
                    }
                )
    return events


class LLMClient:
    """google-genai (Gemma) 封裝。"""

    def __init__(self, api_key: str = "", model: str = "gemma-4-31b-it", client=None) -> None:  # noqa: ANN001
        self._model = model
        self._api_key = api_key
        self._client = client  # 可注入；否則於首次使用時才延遲建立

    def _get_client(self):
        """延遲建立 client：避免未安裝 google-genai / 無金鑰時在建構期就失敗。"""
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def _build_config(self, system: str, tools: list[dict] | None, max_output_tokens: int):
        from google.genai import types

        return types.GenerateContentConfig(
            system_instruction=system,
            tools=[types.Tool(function_declarations=tools)] if tools else None,
            max_output_tokens=max_output_tokens,
        )

    def stream_chat(
        self,
        system: str,
        contents: list[dict],
        tools: list[dict] | None = None,
        max_output_tokens: int = 4096,
    ) -> Iterator[dict]:
        """串流呼叫 Gemma，逐塊 yield 標準事件，結尾 yield {"type": "done"}。

        首次呼叫失敗且尚未輸出任何內容時，重試一次（緩解暫時性速率/配額限制）。
        """
        config = self._build_config(system, tools, max_output_tokens)
        max_retries = max(0, settings.llm_max_retries)
        attempt = 0
        while True:
            emitted = False
            try:
                _rate_limiter.acquire()  # 全域節流：必要時排隊等待，避免觸發速率限制
                stream = self._get_client().models.generate_content_stream(
                    model=self._model, contents=contents, config=config
                )
                for chunk in stream:
                    for event in normalize_chunk(chunk):
                        emitted = True
                        yield event
            except Exception as e:  # noqa: BLE001
                # 已開始輸出、超過重試上限、或非暫時性錯誤 → 不再重試
                if emitted or attempt >= max_retries or not _is_transient(e):
                    raise LLMError(str(e)) from e
                time.sleep(min(2**attempt, 8))  # 指數退避：1, 2, 4, 8…秒
                attempt += 1
                continue

            # 串流正常結束：若零內容（常見於 Gemma MALFORMED_RESPONSE）→ 退避重試
            if not emitted and attempt < max_retries:
                time.sleep(min(2**attempt, 8))
                attempt += 1
                continue
            yield {"type": "done"}
            return
