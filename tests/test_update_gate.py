import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from update_gate import UpdateGate


class FakeManager:
    def __init__(self, update=None, error=None):
        self.update = update
        self.error = error
        self.downloaded = False
        self.applied = False
        self.download_error = None

    def check_for_updates(self):
        if self.error:
            raise self.error
        return self.update

    def download_updates(self, update, progress_callback=None):
        self.downloaded = True
        if self.download_error:
            raise self.download_error

    def apply_updates_and_restart(self, update):
        self.applied = True


class UpdateGateTests(unittest.TestCase):
    @staticmethod
    def update():
        asset = SimpleNamespace(FileName="app-2-full.nupkg", Size=1024)
        return SimpleNamespace(TargetFullRelease=asset)

    def make_gate(self, manager):
        statuses = []
        opened = []
        gate = UpdateGate(lambda: manager, statuses.append, lambda: opened.append(True))
        return gate, statuses, opened

    def test_current_version_opens_report(self):
        gate, statuses, opened = self.make_gate(FakeManager())
        gate._check()
        self.assertEqual(opened, [True])
        self.assertEqual(statuses[0]["phase"], "checking")

    def test_check_failure_remains_locked(self):
        gate, statuses, opened = self.make_gate(FakeManager(error=OSError("offline")))
        gate._check()
        self.assertEqual(opened, [])
        self.assertEqual(statuses[-1]["phase"], "error")
        self.assertFalse(gate._ready)

    def test_new_version_never_opens_old_report(self):
        manager = FakeManager(update=self.update())
        gate, statuses, opened = self.make_gate(manager)
        gate._check()
        self.assertEqual(opened, [])
        self.assertTrue(manager.downloaded)
        self.assertTrue(manager.applied)
        self.assertEqual([s["phase"] for s in statuses],
                         ["checking", "downloading", "verifying", "installing", "error"])
        # Mock apply returns instead of exiting; the old report never opens.

    def test_download_failure_keeps_gate_locked(self):
        manager = FakeManager(update=self.update())
        manager.download_error = OSError("network failed")
        gate, statuses, opened = self.make_gate(manager)
        gate._check()
        self.assertFalse(manager.applied)
        self.assertEqual(opened, [])
        self.assertEqual(statuses[-1]["phase"], "error")


class DownloadProgressTests(unittest.TestCase):
    def test_custom_install_and_fallback_package_paths(self):
        from update_progress import package_directories

        with patch("update_progress.sys.executable", "D:/Apps/Report/current/TempHumidityReport.exe"), \
             patch.dict("update_progress.os.environ", {"LOCALAPPDATA": "C:/Users/Test/AppData/Local"}):
            directories = package_directories("report.id")
        self.assertEqual(directories[0], Path("D:/Apps/Report/packages"))
        self.assertEqual(directories[1], Path("C:/Users/Test/AppData/Local/report.id/packages"))

    def test_bytes_drive_percent_speed_and_eta(self):
        from update_progress import DownloadProgress

        with TemporaryDirectory() as folder:
            now = [0.0]
            target = Path(folder) / "app-2-full.partial"
            progress = DownloadProgress("app-2-full.nupkg", 1024, [Path(folder)], lambda: now[0])
            self.assertEqual(progress.snapshot()["percent"], 0)
            target.write_bytes(b"a" * 256)
            now[0] = 1.0
            first = progress.snapshot()
            self.assertEqual((first["downloaded"], first["percent"], first["eta"]), (256, 25, 3))
            self.assertEqual(first["speed"], 256)
            target.write_bytes(b"a" * 1024)
            now[0] = 2.0
            complete = progress.snapshot()
            self.assertEqual((complete["phase"], complete["percent"]), ("verifying", 100))

    def test_already_cached_full_package_is_complete(self):
        from update_progress import DownloadProgress

        with TemporaryDirectory() as folder:
            (Path(folder) / "app-2-full.nupkg").write_bytes(b"a" * 1024)
            state = DownloadProgress("app-2-full.nupkg", 1024, [Path(folder)]).snapshot()
            self.assertEqual((state["phase"], state["downloaded"]), ("verifying", 1024))

    def test_no_file_means_no_virtual_progress(self):
        from update_progress import DownloadProgress

        with TemporaryDirectory() as folder:
            now = [0.0]
            progress = DownloadProgress("app-2-full.nupkg", 1024, [Path(folder)], lambda: now[0])
            progress.snapshot()
            now[0] = 30
            state = progress.snapshot()
            self.assertEqual((state["downloaded"], state["percent"], state["speed"], state["eta"]),
                             (0, 0, 0.0, None))


if __name__ == "__main__":
    unittest.main()
