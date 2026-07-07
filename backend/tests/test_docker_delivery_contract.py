import unittest
from pathlib import Path


class DockerDeliveryContractTests(unittest.TestCase):
    def test_compose_contract_contains_stage_d_requirements(self):
        compose_path = Path(__file__).resolve().parents[2] / "docker-compose.yml"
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


if __name__ == "__main__":
    unittest.main()
