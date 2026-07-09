import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings:
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./sales_data.db")
    MEMORY_BACKEND: str = os.getenv("MEMORY_BACKEND", "sqlite").strip().lower()
    MEMORY_DATABASE_URL: str = os.getenv("MEMORY_DATABASE_URL", "sqlite:///./memory_data.db")
    MEMORY_VECTOR_DIM: int = int(os.getenv("MEMORY_VECTOR_DIM", "128"))
    MEMORY_INIT_MAX_ATTEMPTS: int = int(os.getenv("MEMORY_INIT_MAX_ATTEMPTS", "1"))
    MEMORY_INIT_RETRY_SECONDS: float = float(os.getenv("MEMORY_INIT_RETRY_SECONDS", "2"))
    DEFAULT_DEMO_DATA_PATH: str = os.getenv(
        "DEFAULT_DEMO_DATA_PATH",
        str(PROJECT_ROOT / "realdata" / "online-retail-uci" / "project_ready_sample_5000.csv"),
    )
    CORS_ORIGINS: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    DEEPSEEK_TIMEOUT: int = int(os.getenv("DEEPSEEK_TIMEOUT", "12"))

    @property
    def deepseek_enabled(self) -> bool:
        return bool(self.DEEPSEEK_API_KEY.strip())

    @property
    def memory_backend_is_pgvector(self) -> bool:
        return self.MEMORY_BACKEND == "pgvector"


settings = Settings()
