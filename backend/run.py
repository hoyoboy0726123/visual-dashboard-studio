"""打包後 exe 的進入點：啟動內嵌後端（同時服務 API 與前端）並開啟瀏覽器。"""
import threading
import webbrowser

import uvicorn

from app.main import app

URL = "http://127.0.0.1:8000"


def _open_browser() -> None:
    webbrowser.open(URL)


def main() -> None:
    print("=" * 56)
    print("  視覺化儀表板工作室 啟動中... 請稍候")
    print(f"  介面將自動開啟：{URL}")
    print("  （關閉此視窗即停止服務）")
    print("=" * 56)
    threading.Timer(2.0, _open_browser).start()
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")


if __name__ == "__main__":
    main()
