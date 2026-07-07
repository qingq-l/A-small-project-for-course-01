import os
import unittest
from datetime import date, datetime
from importlib import reload

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import app.config as config_module
import app.database as database_module
import app.models as models_module
import app.services.agent_service as agent_service_module
import app.services.memory_backends as memory_backends_module
import app.services.memory_service as memory_service_module


@unittest.skipUnless(os.getenv("MEMORY_TEST_DATABASE_URL"), "pgvector test database required")
class HistoryRecallPgvectorTests(unittest.TestCase):
    def setUp(self):
        self.original_env = {
            "MEMORY_BACKEND": os.environ.get("MEMORY_BACKEND"),
            "MEMORY_DATABASE_URL": os.environ.get("MEMORY_DATABASE_URL"),
        }
        os.environ["MEMORY_BACKEND"] = "pgvector"
        os.environ["MEMORY_DATABASE_URL"] = os.environ["MEMORY_TEST_DATABASE_URL"]

        reload(config_module)
        reload(database_module)
        reload(models_module)
        reload(memory_backends_module)
        reload(memory_service_module)
        reload(agent_service_module)

        self.models = models_module
        self.memory_service = memory_service_module
        self.agent_service = agent_service_module
        self.memory_engine = database_module.get_memory_engine()
        self.memory_session_factory = database_module.get_memory_session_factory()

        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        self.session_factory = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.models.Base.metadata.create_all(bind=self.engine)
        self.db = self.session_factory()

        self._reset_pg_memory()
        try:
            self.memory_service.initialize_memory_backend()
        except Exception:
            pass

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        self._reset_pg_memory()
        for key, value in self.original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        reload(config_module)
        reload(database_module)
        reload(models_module)
        reload(memory_backends_module)
        reload(memory_service_module)
        reload(agent_service_module)

    def test_pgvector_backend_indexes_and_recalls_memory(self):
        session = self._create_session("单品分析会话")
        self._add_user_message(session.id, "帮我查询红色盒装口琴的销售数据")
        ai_message = self._add_ai_message(session.id, "红色盒装口琴分析完成")

        memory = self.memory_service.index_agent_reply(self.db, session.id, ai_message, self._build_product_reply())
        self.assertIsNotNone(memory)
        self.assertTrue(hasattr(self.models, "PgAnalysisMemory"))

        with self.memory_session_factory() as memory_db:
            count = memory_db.query(self.models.PgAnalysisMemory).count()
        self.assertGreaterEqual(count, 1)

        rows = self.memory_service.search_memories(self.db, "上次红色盒装口琴是怎么分析的？", limit=3)
        self.assertGreaterEqual(len(rows), 1)
        self.assertIn("红色盒装口琴", rows[0]["products"])

    def test_run_agent_review_questions_still_work_under_pgvector(self):
        self._add_sales_record()

        session = self._create_session("历史复盘会话")
        self._add_user_message(session.id, "帮我查询红色盒装口琴的销售数据")
        ai_message = self._add_ai_message(session.id, "红色盒装口琴分析完成")
        self.memory_service.index_agent_reply(self.db, session.id, ai_message, self._build_product_reply())

        latest_reply = self.agent_service.run_agent(self.db, "上次红色盒装口琴是怎么分析的？")
        self.assertIn("关键观察", latest_reply["content"])

    def _reset_pg_memory(self):
        with self.memory_engine.begin() as conn:
            conn.execute(text("DROP TABLE IF EXISTS analysis_memories_pg"))

    def _create_session(self, title: str):
        session = self.models.ChatSession(title=title, created_at=datetime.now())
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def _add_user_message(self, session_id: int, content: str):
        message = self.models.ChatMessage(
            session_id=session_id,
            role="user",
            content=content,
            created_at=datetime.now(),
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def _add_ai_message(self, session_id: int, content: str):
        message = self.models.ChatMessage(
            session_id=session_id,
            role="assistant",
            content=content,
            msg_type="agent",
            created_at=datetime.now(),
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def _add_sales_record(self):
        record = self.models.SalesRecord(
            date=date(2026, 6, 1),
            product_name="RED  HARMONICA IN BOX",
            category="乐器玩具",
            quantity=12,
            amount=798.0,
            unit_price=66.5,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def _tool_result_event(self, tool_name: str, content: str, result):
        return {
            "type": "tool_result",
            "title": f"观察结果：{tool_name}",
            "content": content,
            "status": "done",
            "tool_name": tool_name,
            "result": result,
        }

    def _build_product_reply(self) -> dict:
        return {
            "content": "该商品处于高贡献单品区间，适合继续补货并维持曝光。",
            "msg_type": "agent",
            "chart_data": {
                "events": [
                    self._tool_result_event(
                        "product_profile",
                        "单品“红色盒装口琴”销售额为 12,300，销量 185 件，销售额排名第 2 位。",
                        {
                            "matched": True,
                            "product": "红色盒装口琴",
                            "raw_product": "RED  HARMONICA IN BOX",
                            "category": "乐器玩具",
                            "total_amount": 12300,
                            "total_qty": 185,
                            "avg_price": 66.49,
                            "quantity_rank": 2,
                            "amount_rank": 2,
                            "amount_share": 11.2,
                            "advice": "建议优先保障库存并维持首页曝光。",
                            "trend": {
                                "dates": ["2026-06-01", "2026-06-08"],
                                "sales": [5200, 7100],
                                "granularity_label": "周粒度",
                            },
                        },
                    ),
                    {
                        "type": "chart",
                        "title": "红色盒装口琴销售额趋势",
                        "chart_title": "红色盒装口琴销售额趋势",
                        "content": "图表工具已根据分析结果生成可视化。",
                        "status": "done",
                    },
                    {
                        "type": "final_answer",
                        "title": "分析结论",
                        "content": "该商品处于高贡献单品区间，适合继续补货并维持曝光。",
                        "status": "done",
                    },
                ]
            },
        }


if __name__ == "__main__":
    unittest.main()
