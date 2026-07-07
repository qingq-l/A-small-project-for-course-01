import unittest
from pathlib import Path


class DockerDeliveryContractTests(unittest.TestCase):
    def test_compose_contract_contains_stage_d_requirements(self):
        root_path = Path(__file__).resolve().parents[2]
        compose_path = root_path / "docker-compose.yml"
        self.assertTrue(compose_path.exists(), "docker-compose.yml should exist at the repo root")

        compose_text = compose_path.read_text(encoding="utf-8")

        expected_tokens = [
            "frontend:",
            "backend:",
            "postgres:",
            "pgvector/pgvector:pg16",
            "MEMORY_BACKEND: pgvector",
            "postgres_data:",
            "backend_data:",
            "VITE_API_BASE_URL: http://localhost:8000",
        ]

        for token in expected_tokens:
            self.assertIn(token, compose_text)

    def test_context_dockerignore_files_exclude_local_runtime_artifacts(self):
        root_path = Path(__file__).resolve().parents[2]
        frontend_ignore = (root_path / "frontend" / ".dockerignore").read_text(encoding="utf-8")
        backend_ignore = (root_path / "backend" / ".dockerignore").read_text(encoding="utf-8")

        for token in ["node_modules", "dist", ".env"]:
            self.assertIn(token, frontend_ignore)

        for token in ["__pycache__", "*.pyc", ".venv", ".env", "*.db"]:
            self.assertIn(token, backend_ignore)


if __name__ == "__main__":
    unittest.main()
