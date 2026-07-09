import tempfile
import textwrap
import unittest
from datetime import date
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import SalesRecord
from app.services import data_service


class DefaultDemoDatasetTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=engine)
        self.session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        self.db = self.session_factory()

    def tearDown(self):
        self.db.close()

    def test_reset_to_default_demo_dataset_replaces_existing_rows_with_standardized_csv(self):
        self.db.add(SalesRecord(
            date=date(2024, 12, 1),
            product_name="临时小样本",
            category="未分类",
            quantity=1,
            amount=9.9,
            unit_price=9.9,
        ))
        self.db.commit()

        with tempfile.TemporaryDirectory() as tmp_dir:
            dataset_path = Path(tmp_dir) / "project_ready_sample_5000.csv"
            dataset_path.write_text(textwrap.dedent("""\
                date,product_name,category,quantity,amount,unit_price
                2024-12-01,商品A,家居装饰,3,30.0,10.0
                2024-12-02,商品B,厨房餐具,5,25.0,5.0
            """), encoding="utf-8")

            imported_count = data_service.reset_to_default_demo_dataset(self.db, str(dataset_path))

        rows = self.db.query(SalesRecord).order_by(SalesRecord.date.asc(), SalesRecord.product_name.asc()).all()
        self.assertEqual(imported_count, 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].product_name, "商品A")
        self.assertEqual(rows[1].product_name, "商品B")


if __name__ == "__main__":
    unittest.main()
