"""Windows entry point. Report data is processed only inside the private WebView."""

from __future__ import annotations

import sys
from pathlib import Path

import velopack

# Velopack must handle install/update hooks before other application startup.
if __name__ == "__main__":
    velopack.App().run()

import webview
from velopack import GithubSource

from printing import show_print_ui
from update_gate import UpdateGate
from version import APP_NAME, APP_VERSION, REPOSITORY_URL


GATE_HTML = """<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>檢查更新</title><style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f4f6f9;
font:16px 'Microsoft JhengHei',sans-serif;color:#243447}
main{width:min(420px,calc(100% - 40px));background:white;border-radius:14px;
padding:32px;box-shadow:0 12px 36px #2030401c}h1{font-size:21px;margin:0 0 20px}
p{line-height:1.7}button{padding:10px 18px;margin:12px 10px 0 0;border:0;
border-radius:7px;background:#16715b;color:white;font:inherit;cursor:pointer}
button.secondary{background:#e9edf0;color:#243447}button:disabled{opacity:.5}
</style><main><h1>溫濕度分析報表</h1><p id="status" role="status">準備檢查更新…</p>
<button id="retry" onclick="window.pywebview.api.retry()" disabled>重試</button>
<button class="secondary" onclick="window.pywebview.api.close()">關閉</button></main>
<script>function showStatus(message,failed){document.getElementById('status').textContent=message;
document.getElementById('retry').disabled=!failed}</script></html>"""


def bundled_path(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def main() -> None:
    window = webview.create_window(f"{APP_NAME} {APP_VERSION}", html=GATE_HTML,
                                   width=560, height=320, min_size=(440, 280))

    def show_status(message: str, failed: bool) -> None:
        # json.dumps prevents a status string from becoming executable JavaScript.
        import json

        try:
            window.evaluate_js(f"showStatus({json.dumps(message)}, {str(failed).lower()})")
        except Exception:
            pass  # The user may have closed the window during a network request.

    def open_report() -> None:
        window.load_url(str(bundled_path("report.html")))
        window.resize(1280, 860)

    def make_manager():
        return velopack.UpdateManager(GithubSource(REPOSITORY_URL))

    gate = UpdateGate(make_manager, show_status, open_report)

    class Bridge:
        def retry(self) -> bool:
            return gate.retry()

        def close(self) -> None:
            window.destroy()

        def print_report(self) -> None:
            show_print_ui(window)

    bridge = Bridge()
    window.expose(bridge.retry, bridge.close, bridge.print_report)
    webview.start(func=gate.retry, private_mode=True)


if __name__ == "__main__":
    main()
