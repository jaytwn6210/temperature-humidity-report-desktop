"""Mandatory startup update check, independent of the UI toolkit."""

from __future__ import annotations

from threading import Lock, Thread
from typing import Callable, Protocol


class UpdateManager(Protocol):
    def check_for_updates(self): ...

    def download_updates(self, update, progress_callback=None): ...

    def apply_updates_and_restart(self, update): ...


class UpdateGate:
    def __init__(
        self,
        make_manager: Callable[[], UpdateManager],
        show_status: Callable[[str, bool], None],
        open_report: Callable[[], None],
    ) -> None:
        self._make_manager = make_manager
        self._show_status = show_status
        self._open_report = open_report
        self._lock = Lock()
        self._running = False
        self._ready = False

    def retry(self) -> bool:
        with self._lock:
            if self._running or self._ready:
                return False
            self._running = True
        Thread(target=self._check, daemon=True, name="update-check").start()
        return True

    def _check(self) -> None:
        try:
            self._show_status("正在檢查更新…", False)
            manager = self._make_manager()
            update = manager.check_for_updates()
            if update is None:
                self._open_report()
                with self._lock:
                    self._ready = True
                return
            self._show_status("發現新版本，正在下載更新…", False)

            def progress(value: int) -> None:
                self._show_status(f"正在下載更新… {value}%", False)

            manager.download_updates(update, progress)
            self._show_status("正在安裝更新並重新啟動…", False)
            manager.apply_updates_and_restart(update)
            # A successful apply should terminate this process. Never unlock the old version.
            raise RuntimeError("更新器未重新啟動程式。")
        except Exception:
            self._show_status("無法確認或安裝最新版本。請檢查網路後重試，或關閉程式。", True)
        finally:
            with self._lock:
                self._running = False
