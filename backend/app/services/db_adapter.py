from sqlalchemy.orm import Session

from . import data_service


class SalesDatabaseAdapter:
    """Small boundary around the current database implementation."""

    def __init__(self, db: Session):
        self.db = db

    def status(self) -> dict:
        return data_service.get_data_status(self.db)

    def has_data(self) -> bool:
        return bool(self.status().get("loaded"))
