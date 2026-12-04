import unittest

from update_gate import UpdateGate


class FakeManager:
    def __init__(self, update=None, error=None):
        self.update = update
        self.error = error
        self.downloaded = False
        self.applied = False

    def check_for_updates(self):
        if self.error:
            raise self.error
        return self.update

    def download_updates(self, update, progress_callback=None):
        self.downloaded = True
        if progress_callback:
            progress_callback(50)

    def apply_updates_and_restart(self, update):
        self.applied = True


class UpdateGateTests(unittest.TestCase):
    def make_gate(self, manager):
        statuses = []
        opened = []
        gate = UpdateGate(lambda: manager, lambda msg, fail: statuses.append((msg, fail)),
                          lambda: opened.append(True))
        return gate, statuses, opened

    def test_current_version_opens_report(self):
        gate, statuses, opened = self.make_gate(FakeManager())
        gate._check()
        self.assertEqual(opened, [True])
        self.assertFalse(statuses[-1][1])

    def test_check_failure_remains_locked(self):
        gate, statuses, opened = self.make_gate(FakeManager(error=OSError("offline")))
        gate._check()
        self.assertEqual(opened, [])
        self.assertTrue(statuses[-1][1])
        self.assertFalse(gate._ready)

    def test_new_version_never_opens_old_report(self):
        manager = FakeManager(update=object())
        gate, statuses, opened = self.make_gate(manager)
        gate._check()
        self.assertEqual(opened, [])
        self.assertTrue(manager.downloaded)
        self.assertTrue(manager.applied)
        self.assertTrue(statuses[-1][1])  # Mock apply returns instead of exiting.


if __name__ == "__main__":
    unittest.main()
