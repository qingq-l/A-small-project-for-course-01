import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.services import agent_service


class AgentLlmPlannerTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
        self.db = TestingSessionLocal()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_llm_plan_can_override_rule_tool_sequence(self):
        query = "请分析样本窗口内热销和滞销商品，并给出备货建议"
        llm_plan = [
            {
                "tool": "sales_summary",
                "reason": "先确认整体盘面。",
                "params": {"days": 14},
            },
            {
                "tool": "ranking",
                "reason": "再查看热销商品。",
                "params": {"top_n": 4, "days": 14},
            },
        ]

        with patch.object(agent_service.llm_service, "plan_tool_calls", return_value=llm_plan):
            plan = agent_service._build_plan(self.db, query)

        self.assertEqual([step["tool"] for step in plan], ["sales_summary", "ranking"])
        self.assertEqual(plan[0]["params"]["days"], 14)
        self.assertEqual(plan[1]["params"]["top_n"], 4)

    def test_invalid_llm_plan_params_fall_back_to_rule_plan(self):
        query = "请分析样本窗口内热销和滞销商品，并给出备货建议"
        invalid_llm_plan = [
            {
                "tool": "ranking",
                "reason": "直接看排行。",
                "params": {"top_n": 999, "days": 14},
            }
        ]

        with patch.object(agent_service.llm_service, "plan_tool_calls", return_value=invalid_llm_plan):
            plan = agent_service._build_plan(self.db, query)

        self.assertEqual(
            [step["tool"] for step in plan],
            ["sales_summary", "ranking", "bottom_products", "category_share", "business_recommendation"],
        )

    def test_missing_llm_plan_falls_back_to_rule_plan(self):
        query = "请分析样本窗口内热销和滞销商品，并给出备货建议"

        with patch.object(agent_service.llm_service, "plan_tool_calls", return_value=None):
            plan = agent_service._build_plan(self.db, query)

        self.assertEqual(
            [step["tool"] for step in plan],
            ["sales_summary", "ranking", "bottom_products", "category_share", "business_recommendation"],
        )


if __name__ == "__main__":
    unittest.main()
