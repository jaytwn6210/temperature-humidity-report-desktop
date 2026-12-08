"""Read the bytes Velopack has actually written while downloading a full package."""

from __future__ import annotations

import os
import sys
import time
from collections import deque
from pathlib import Path
from typing import Callable, Iterable


def package_directories(app_id: str) -> tuple[Path, ...]:
    """Velopack uses the install root, or LocalAppData if that root is read-only."""
    candidates: list[Path] = []
    executable_dir = Path(sys.executable).resolve().parent
    if executable_dir.name.lower() == "current":
        candidates.append(executable_dir.parent / "packages")
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / app_id / "packages")
    return tuple(dict.fromkeys(candidates))


class DownloadProgress:
    def __init__(
        self,
        file_name: str,
        total_bytes: int,
        directories: Iterable[Path],
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if total_bytes <= 0:
            raise ValueError("Update package size is unavailable.")
        name = Path(file_name).name
        if not name.lower().endswith(".nupkg"):
            raise ValueError("Unexpected update package name.")
        self.total_bytes = total_bytes
        self._paths = tuple(Path(folder) / name for folder in directories)
        self._clock = clock
        self._samples: deque[tuple[float, int]] = deque()
        self._last_downloaded = 0

    def _on_disk(self) -> int:
        found: list[tuple[float, int]] = []
        for target in self._paths:
            for path in (target.with_suffix(".partial"), target):
                try:
                    details = path.stat()
                except (FileNotFoundError, PermissionError, OSError):
                    continue
                found.append((details.st_mtime, details.st_size))
        return min(max(found, key=lambda item: item[0])[1], self.total_bytes) if found else 0

    def snapshot(self) -> dict[str, int | float | None | str]:
        now = self._clock()
        downloaded = max(self._last_downloaded, self._on_disk())
        self._last_downloaded = downloaded
        self._samples.append((now, downloaded))
        while len(self._samples) > 2 and now - self._samples[0][0] > 5:
            self._samples.popleft()
        start_time, start_bytes = self._samples[0]
        elapsed = max(now - start_time, 0)
        speed = max(0.0, (downloaded - start_bytes) / elapsed) if elapsed else 0.0
        complete = downloaded >= self.total_bytes
        eta = max(0, int((self.total_bytes - downloaded) / speed)) if speed > 0 and not complete else None
        return {
            "phase": "verifying" if complete else "downloading",
            "downloaded": downloaded,
            "total": self.total_bytes,
            "percent": min(100, int(downloaded * 100 / self.total_bytes)),
            "speed": 0.0 if complete else speed,
            "eta": 0 if complete else eta,
        }
