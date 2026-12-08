"""Mandatory startup update check, independent of the UI toolkit."""

from __future__ import annotations

from pathlib import Path
from threading import Event, Lock, Thread
from typing import Callable, Protocol

from update_progress import DownloadProgress


class UpdateManager(Protocol):
    def check_for_updates(self): ...

    def download_updates(self, update, progress_callback=None): ...

    def apply_updates_and_restart(self, update): ...


class UpdateGate:
    def __init__(
        self,
        make_manager: Callable[[], UpdateManager],
        show_state: Callable[[dict], None],
        open_report: Callable[[], None],
        package_dirs: tuple[Path, ...] = (),
    ) -> None:
        self._make_manager = make_manager
        self._show_state = show_state
        self._open_report = open_report
        self._package_dirs = package_dirs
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
            self._show_state({"phase": "checking"})
            manager = self._make_manager()
            update = manager.check_for_updates()
            if update is None:
                self._open_report()
                with self._lock:
                    self._ready = True
                return
            asset = update.TargetFullRelease
            tracker = DownloadProgress(asset.FileName, asset.Size, self._package_dirs)
            self._show_state(tracker.snapshot())
            stop_monitor = Event()

            def monitor() -> None:
                while not stop_monitor.wait(0.2):
                    self._show_state(tracker.snapshot())

            watcher = Thread(target=monitor, daemon=True, name="download-progress")
            watcher.start()
            try:
                manager.download_updates(update)
            finally:
                stop_monitor.set()
                watcher.join(timeout=1)
            self._show_state({"phase": "verifying", "downloaded": asset.Size,
                              "total": asset.Size, "percent": 100, "speed": 0, "eta": 0})
            self._show_state({"phase": "installing", "downloaded": asset.Size,
                              "total": asset.Size, "percent": 100, "speed": 0, "eta": 0})
            manager.apply_updates_and_restart(update)
            # A successful apply should terminate this process. Never unlock the old version.
            raise RuntimeError("更新器未重新啟動程式。")
        except Exception:
            self._show_state({"phase": "error", "message": "無法確認或安裝最新版本。請檢查網路後重試，或關閉程式。"})
        finally:
            with self._lock:
                self._running = False
