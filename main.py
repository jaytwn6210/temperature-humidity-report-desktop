"""Windows entry point. Report data is processed only inside the private WebView."""

from __future__ import annotations

import sys
import json
from pathlib import Path

import velopack

# Velopack must handle install/update hooks before other application startup.
if __name__ == "__main__":
    velopack.App().run()

import webview
from velopack import GithubSource

from printing import show_print_ui
from update_gate import UpdateGate
from update_progress import package_directories
from version import APP_ID, APP_NAME, APP_VERSION, REPOSITORY_URL


def bundled_path(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def main() -> None:
    window = webview.create_window(
        f"{APP_NAME} {APP_VERSION}",
        html=bundled_path("update_screen.html").read_text(encoding="utf-8"),
        width=640, height=490, min_size=(560, 440),
    )

    def show_state(state: dict) -> None:
        # JSON encoding prevents UI text from becoming executable JavaScript.
        try:
            window.evaluate_js(f"renderState({json.dumps(state, ensure_ascii=False)})")
        except Exception:
            pass  # The user may have closed the window during a network request.

    def open_report() -> None:
        window.load_url(str(bundled_path("report.html")))
        window.resize(1280, 860)

    def make_manager():
        return velopack.UpdateManager(GithubSource(REPOSITORY_URL))

    gate = UpdateGate(make_manager, show_state, open_report, package_directories(APP_ID))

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
