"""Open the native WebView2 print preview from pywebview's UI thread."""

from __future__ import annotations


def show_print_ui(window) -> None:
    from System import Action

    def open_dialog() -> None:
        window.native.webview.CoreWebView2.ShowPrintUI()

    window.native.Invoke(Action(open_dialog))
