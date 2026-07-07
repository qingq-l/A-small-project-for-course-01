import unittest
from datetime import date, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import ChatMessage, ChatSession, SalesRecord
from app.services import agent_service, memory_service


class HistoryRecallStageBTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
        self.db = TestingSessionLocal()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_skip_index_when_reply_only_contains_history_recall(self):
        session = self._create_session("历史复盘会话")
        self._add_user_message(session.id, "上次红色盒装口琴是怎么分析的？")
        ai_message = self._add_ai_message(session.id, "历史回顾结果")

        history_only_reply = {
            "content": "我找到了一次相关历史分析。",
            "msg_type": "agent",
            "chart_data": {
                "events": [
                    self._tool_result_event("history_recall", "已找到 1 条相关历史记录。", [{"title": "历史分析 A"}]),
                    {"type": "final_answer", "title": "分析结论", "content": "参考上次结果即可。"},
                ]
            },
        }

        memory = memory_service.index_agent_reply(self.db, session.id, ai_message, history_only_reply)
        self.assertIsNone(memory)
        self.assertEqual(memory_service.search_memories(self.db, "红色盒装口琴", limit=3), [])

    def test_search_returns_structured_memory_fields(self):
        session = self._create_session("单品分析会话")
        self._add_user_message(session.id, "帮我查询红色盒装口琴的销售数据")
        ai_message = self._add_ai_message(session.id, "红色盒装口琴分析完成")
        reply = self._build_product_reply()

        memory = memory_service.index_agent_reply(self.db, session.id, ai_message, reply)
        self.assertIsNotNone(memory)

        rows = memory_service.search_memories(self.db, "上次红色盒装口琴是怎么分析的", limit=3)
        self.assertGreaterEqual(len(rows), 1)
        first = rows[0]
        self.assertEqual(first["session_title"], "单品分析会话")
        self.assertIn("红色盒装口琴", first["products"])
        self.assertGreaterEqual(len(first["observations"]), 1)
        self.assertGreaterEqual(len(first["recommendations"]), 1)
        self.assertGreaterEqual(len(first["chart_titles"]), 1)
        self.assertTrue(first["final_answer"])

    def test_latest_review_answer_includes_observations_and_recommendations(self):
        memories = [
            self._memory_item(
                title="红色盒装口琴单品分析",
                summary="用户问题：帮我查询红色盒装口琴的销售数据",
                observations=["销量排名第 2，销售额占全局约 11.2%。"],
                recommendations=["优先保障库存并维持首页曝光。"],
                chart_titles=["红色盒装口琴销售额趋势"],
                final_answer="该商品处于高贡献单品区间，适合继续补货。",
                score=0.93,
            )
        ]

        answer = agent_service._compose_final_answer(
            "上次这个商品是怎么分析的",
            [],
            {"history_recall": {"data": memories}},
        )
        self.assertIn("关键观察", answer)
        self.assertIn("优先保障库存并维持首页曝光", answer)
        self.assertIn("红色盒装口琴单品分析", answer)

    def test_consistency_review_compares_recommendations(self):
        memories = [
            self._memory_item(
                title="家居收纳品类分析 A",
                summary="最近一次收纳品类复盘",
                categories=["家居收纳"],
                recommendations=["优先保障主力款库存。", "保留首页曝光资源。"],
                observations=["主力 SKU 贡献集中。"],
                final_answer="建议继续围绕头部商品做资源倾斜。",
                score=0.91,
            ),
            self._memory_item(
                title="家居收纳品类分析 B",
                summary="更早一次收纳品类复盘",
                categories=["家居收纳"],
                recommendations=["优先保障主力款库存。", "保留首页曝光资源。"],
                observations=["头部款依旧稳定承接需求。"],
                final_answer="建议维持相同策略。",
                score=0.88,
            ),
        ]

        answer = agent_service._compose_final_answer(
            "最近几次对这个品类的建议是否一致",
            [],
            {"history_recall": {"data": memories}},
        )
        self.assertIn("最近几次", answer)
        self.assertIn("一致", answer)
        self.assertIn("优先保障主力款库存", answer)

    def test_similar_case_answer_mentions_reference_case(self):
        memories = [
            self._memory_item(
                title="节庆装饰销量下滑复盘",
                summary="一次销量突降案例",
                signals=["销量下滑", "异常波动", "2026-06-20"],
                observations=["活动结束后销量快速回落，且页面曝光同步下降。"],
                recommendations=["先排查流量入口，再决定是否做促销。"],
                final_answer="这是典型的活动结束后回落案例。",
                focus_type="anomaly_review",
                score=0.89,
            ),
            self._memory_item(
                title="礼品摆件销量异常复盘",
                summary="另一条突降案例",
                signals=["突降", "异常", "2026-06-12"],
                observations=["库存深度正常，但转化率明显变差。"],
                recommendations=["优先检查详情页和价格带。"],
                final_answer="更像转化侧问题。",
                focus_type="anomaly_review",
                score=0.84,
            ),
        ]

        answer = agent_service._compose_final_answer(
            "有没有类似的销量下滑案例",
            [],
            {"history_recall": {"data": memories}},
        )
        self.assertIn("类似案例", answer)
        self.assertIn("节庆装饰销量下滑复盘", answer)
        self.assertTrue("先排查流量入口" in answer or "检查详情页和价格带" in answer)

    def test_run_agent_answers_three_history_review_question_types(self):
        self._add_sales_record()

        product_session = self._create_session("单品分析会话")
        self._add_user_message(product_session.id, "帮我查询红色盒装口琴的销售数据")
        product_ai_message = self._add_ai_message(product_session.id, "红色盒装口琴分析完成")
        memory_service.index_agent_reply(self.db, product_session.id, product_ai_message, self._build_product_reply())

        category_session = self._create_session("品类经营复盘")
        self._add_user_message(category_session.id, "请根据当前销售数据给我经营优化建议")
        category_ai_message = self._add_ai_message(category_session.id, "家居收纳品类经营建议")
        memory_service.index_agent_reply(self.db, category_session.id, category_ai_message, self._build_category_reply())

        category_session_b = self._create_session("品类经营复盘（二）")
        self._add_user_message(category_session_b.id, "请继续复盘家居收纳品类的经营建议")
        category_ai_message_b = self._add_ai_message(category_session_b.id, "家居收纳品类经营建议二")
        memory_service.index_agent_reply(self.db, category_session_b.id, category_ai_message_b, self._build_category_reply_variant())

        anomaly_session = self._create_session("异常波动复盘")
        self._add_user_message(anomaly_session.id, "请检查销售数据是否存在异常波动")
        anomaly_ai_message = self._add_ai_message(anomaly_session.id, "异常波动分析完成")
        memory_service.index_agent_reply(self.db, anomaly_session.id, anomaly_ai_message, self._build_anomaly_reply())

        anomaly_session_b = self._create_session("异常波动复盘（二）")
        self._add_user_message(anomaly_session_b.id, "请复盘类似的销量下滑案例")
        anomaly_ai_message_b = self._add_ai_message(anomaly_session_b.id, "异常波动分析补充")
        memory_service.index_agent_reply(self.db, anomaly_session_b.id, anomaly_ai_message_b, self._build_anomaly_reply_variant())

        latest_reply = agent_service.run_agent(self.db, "上次红色盒装口琴是怎么分析的？")
        consistency_reply = agent_service.run_agent(self.db, "最近几次对这个品类的建议是否一致？")
        similar_reply = agent_service.run_agent(self.db, "有没有类似的销量下滑案例？")

        self.assertEqual(latest_reply["chart_data"]["plan"][0]["tool"], "history_recall")
        self.assertIn("关键观察", latest_reply["content"])
        self.assertIn("最近几次", consistency_reply["content"])
        self.assertIn("整体比较一致", consistency_reply["content"])
        self.assertIn("优先保障主力款库存", consistency_reply["content"])
        self.assertIn("类似案例", similar_reply["content"])
        self.assertIn("流量入口", similar_reply["content"])

    def _create_session(self, title: str) -> ChatSession:
        session = ChatSession(title=title, created_at=datetime.now())
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def _add_user_message(self, session_id: int, content: str) -> ChatMessage:
        message = ChatMessage(session_id=session_id, role="user", content=content, created_at=datetime.now())
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def _add_ai_message(self, session_id: int, content: str) -> ChatMessage:
        message = ChatMessage(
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

    def _add_sales_record(self) -> SalesRecord:
        record = SalesRecord(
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
                        "单品「红色盒装口琴」销售额为 ¥12,300，销量 185 件，销售额排名第 2 位。",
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

    def _build_category_reply(self) -> dict:
        return {
            "content": "建议继续围绕头部商品做资源倾斜，并优先保障主力款库存。",
            "msg_type": "agent",
            "chart_data": {
                "events": [
                    self._tool_result_event(
                        "category_share",
                        "家居收纳品类贡献最高，销售额占比约 38%。",
                        [
                            {"name": "家居收纳", "value": 38000},
                            {"name": "节庆装饰", "value": 21000},
                        ],
                    ),
                    self._tool_result_event(
                        "business_recommendation",
                        "重点建议是优先保障主力款库存、保留首页曝光资源。",
                        [
                            {
                                "title": "保障主力款库存",
                                "suggestion": "优先保障主力款库存。",
                                "evidence": "头部 SKU 贡献集中。",
                            },
                            {
                                "title": "保留首页曝光资源",
                                "suggestion": "保留首页曝光资源。",
                                "evidence": "头部款持续承接需求。",
                            },
                        ],
                    ),
                    {
                        "type": "final_answer",
                        "title": "分析结论",
                        "content": "建议继续围绕头部商品做资源倾斜，并优先保障主力款库存。",
                        "status": "done",
                    },
                ]
            },
        }

    def _build_anomaly_reply(self) -> dict:
        return {
            "content": "这是一次典型的活动结束后销量回落案例，优先检查流量入口和转化变化。",
            "msg_type": "agent",
            "chart_data": {
                "events": [
                    self._tool_result_event(
                        "anomaly_detection",
                        "2026-06-20 出现销量突降，活动结束后流量同步回落。",
                        [
                            {"date": "2026-06-20", "type": "突降"},
                            {"date": "2026-06-12", "type": "异常"},
                        ],
                    ),
                    self._tool_result_event(
                        "business_recommendation",
                        "建议先排查流量入口，再决定是否做促销。",
                        [
                            {
                                "title": "排查流量入口",
                                "suggestion": "先排查流量入口，再决定是否做促销。",
                                "evidence": "活动结束后销量快速回落。",
                            }
                        ],
                    ),
                    {
                        "type": "final_answer",
                        "title": "分析结论",
                        "content": "这是一次典型的活动结束后销量回落案例，优先检查流量入口和转化变化。",
                        "status": "done",
                    },
                ]
            },
        }

    def _build_category_reply_variant(self) -> dict:
        return {
            "content": "家居收纳品类仍应优先保障主力款库存，并继续保留首页曝光资源。",
            "msg_type": "agent",
            "chart_data": {
                "events": [
                    self._tool_result_event(
                        "category_share",
                        "家居收纳品类仍是头部贡献来源，销售额占比保持在 35% 以上。",
                        [
                            {"name": "家居收纳", "value": 35200},
                            {"name": "节庆装饰", "value": 19800},
                        ],
                    ),
                    self._tool_result_event(
                        "business_recommendation",
                        "建议继续优先保障主力款库存，并保留首页曝光资源。",
                        [
                            {
                                "title": "保障主力款库存",
                                "suggestion": "优先保障主力款库存。",
                                "evidence": "头部 SKU 持续承担主要销量。",
                            },
                            {
                                "title": "保留首页曝光资源",
                                "suggestion": "保留首页曝光资源。",
                                "evidence": "头部商品仍在稳定承接需求。",
                            },
                        ],
                    ),
                    {
                        "type": "final_answer",
                        "title": "分析结论",
                        "content": "家居收纳品类仍应优先保障主力款库存，并继续保留首页曝光资源。",
                        "status": "done",
                    },
                ]
            },
        }

    def _build_anomaly_reply_variant(self) -> dict:
        return {
            "content": "这同样是一次活动结束后的销量回落案例，优先检查流量入口和转化链路。",
            "msg_type": "agent",
            "chart_data": {
                "events": [
                    self._tool_result_event(
                        "anomaly_detection",
                        "2026-06-28 出现销量下滑，活动结束后流量回落且转化变差。",
                        [
                            {"date": "2026-06-28", "type": "下滑"},
                            {"date": "2026-06-28", "type": "异常"},
                        ],
                    ),
                    self._tool_result_event(
                        "business_recommendation",
                        "建议先检查流量入口，再排查详情页转化。",
                        [
                            {
                                "title": "检查流量入口",
                                "suggestion": "先检查流量入口，再排查详情页转化。",
                                "evidence": "流量与转化同步走弱。",
                            }
                        ],
                    ),
                    {
                        "type": "final_answer",
                        "title": "分析结论",
                        "content": "这同样是一次活动结束后的销量回落案例，优先检查流量入口和转化链路。",
                        "status": "done",
                    },
                ]
            },
        }

    def _memory_item(
        self,
        title: str,
        summary: str,
        observations=None,
        recommendations=None,
        chart_titles=None,
        signals=None,
        products=None,
        categories=None,
        final_answer: str = "",
        focus_type: str = "general_review",
        score: float = 0.8,
    ) -> dict:
        return {
            "id": 1,
            "session_id": 1,
            "session_title": "测试会话",
            "message_id": 1,
            "title": title,
            "summary": summary,
            "query": "",
            "focus_type": focus_type,
            "products": products or [],
            "categories": categories or [],
            "observations": observations or [],
            "recommendation_titles": [],
            "recommendations": recommendations or [],
            "chart_titles": chart_titles or [],
            "signals": signals or [],
            "tool_names": [],
            "final_answer": final_answer,
            "keywords": [],
            "score": score,
            "created_at": "2026-07-07T12:00:00",
        }


if __name__ == "__main__":
    unittest.main()
