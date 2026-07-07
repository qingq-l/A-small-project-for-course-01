import unittest
from pathlib import Path


class DockerDeliveryDocsTests(unittest.TestCase):
    def test_docker_delivery_guide_mentions_required_commands(self):
        guide_path = Path(__file__).resolve().parents[2] / "docs" / "docker-delivery.md"
        guide_text = guide_path.read_text(encoding="utf-8")

        expected_tokens = [
            "docker compose up --build",
            "docker compose down",
            "docker compose down -v",
            "http://localhost:4173",
            "http://localhost:8000/api/health",
            "MEMORY_BACKEND=pgvector",
        ]

        for token in expected_tokens:
            self.assertIn(token, guide_text)
