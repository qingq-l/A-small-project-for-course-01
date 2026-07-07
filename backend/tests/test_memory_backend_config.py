import os
import unittest
from importlib import reload

import app.config as config_module
import app.database as database_module


class MemoryBackendConfigTests(unittest.TestCase):
    def setUp(self):
        self.original_env = {
            "MEMORY_BACKEND": os.environ.get("MEMORY_BACKEND"),
            "MEMORY_DATABASE_URL": os.environ.get("MEMORY_DATABASE_URL"),
        }

    def tearDown(self):
        for key, value in self.original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        reload(config_module)
        reload(database_module)

    def test_memory_backend_defaults_to_sqlite(self):
        os.environ.pop("MEMORY_BACKEND", None)
        os.environ.pop("MEMORY_DATABASE_URL", None)

        reload(config_module)
        reload(database_module)

        self.assertEqual(config_module.settings.MEMORY_BACKEND, "sqlite")
        self.assertTrue(config_module.settings.MEMORY_DATABASE_URL.startswith("sqlite:///"))
        self.assertTrue(str(database_module.get_memory_engine().url).startswith("sqlite:///"))

    def test_pgvector_backend_uses_independent_memory_url(self):
        os.environ["MEMORY_BACKEND"] = "pgvector"
        os.environ["MEMORY_DATABASE_URL"] = (
            "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/sales_memory"
        )

        reload(config_module)
        reload(database_module)

        self.assertEqual(config_module.settings.MEMORY_BACKEND, "pgvector")
        self.assertIn(
            "postgresql+psycopg://",
            str(database_module.get_memory_engine().url),
        )


if __name__ == "__main__":
    unittest.main()
