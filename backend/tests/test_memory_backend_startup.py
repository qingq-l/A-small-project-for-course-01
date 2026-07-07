import unittest
from unittest.mock import patch

from app.services import memory_service


class _FlakyStore:
    def __init__(self, failures_before_success):
        self.failures_before_success = failures_before_success
        self.calls = 0

    def ensure_ready(self):
        self.calls += 1
        if self.calls <= self.failures_before_success:
            raise RuntimeError("database not ready yet")


class MemoryBackendStartupTests(unittest.TestCase):
    def test_initialize_memory_backend_retries_until_ready(self):
        store = _FlakyStore(failures_before_success=2)
        sleeps = []

        with patch.object(memory_service, "_get_store", return_value=store), \
             patch.object(memory_service.settings, "MEMORY_INIT_MAX_ATTEMPTS", 3), \
             patch.object(memory_service.settings, "MEMORY_INIT_RETRY_SECONDS", 0.25):
            memory_service.initialize_memory_backend(sleep_fn=sleeps.append)

        self.assertEqual(store.calls, 3)
        self.assertEqual(sleeps, [0.25, 0.25])

    def test_initialize_memory_backend_raises_after_final_attempt(self):
        store = _FlakyStore(failures_before_success=5)
        sleeps = []

        with patch.object(memory_service, "_get_store", return_value=store), \
             patch.object(memory_service.settings, "MEMORY_INIT_MAX_ATTEMPTS", 2), \
             patch.object(memory_service.settings, "MEMORY_INIT_RETRY_SECONDS", 0.5):
            with self.assertRaisesRegex(RuntimeError, "database not ready yet"):
                memory_service.initialize_memory_backend(sleep_fn=sleeps.append)

        self.assertEqual(store.calls, 2)
        self.assertEqual(sleeps, [0.5])


if __name__ == "__main__":
    unittest.main()
