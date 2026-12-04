"""Manual-only preview with synthetic data; not included in the installer."""

from pathlib import Path
import sys

import webview
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from printing import show_print_ui


window = webview.create_window("溫濕度報表合成資料預覽", str(Path(__file__).resolve().parents[1] / "report.html"),
                               width=1280, height=860)


class Bridge:
    def print_report(self) -> None:
        show_print_ui(window)


window.expose(Bridge().print_report)


def load_synthetic_report() -> None:
    window.evaluate_js(r"""
      const csv = 'YYYY/MM/DD,HH:MM:SS,温度(℃),温度状态,湿度(%RH),湿度状态\n'
        + '2026/10/19,12:00:00,25,,60,\n'
        + '2026/10/19,12:01:00,36,,80,\n';
      const transfer = new DataTransfer();
      transfer.items.add(new File([csv], 'synthetic.csv', {type: 'text/csv'}));
      document.getElementById('upload-zone').dispatchEvent(
        new DragEvent('drop', {dataTransfer: transfer, bubbles: true}));
      setTimeout(() => {
        const date = document.getElementById('week-start');
        date.value = '2026-10-19';
        date.dispatchEvent(new Event('change', {bubbles: true}));
      }, 250);
    """)


window.events.loaded += load_synthetic_report
webview.start(private_mode=True)
