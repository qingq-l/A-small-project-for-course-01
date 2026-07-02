"""
功能测试脚本：验证后端 API 和核心业务逻辑
"""
import requests
import time
import sys

BASE = "http://localhost:8000"
passed = 0
failed = 0

def test(name, func):
    global passed, failed
    try:
        func()
        passed += 1
        print(f"  [PASS] {name}")
    except Exception as e:
        failed += 1
        print(f"  [FAIL] {name}: {e}")

def assert_eq(a, b, msg=""):
    if a != b:
        raise AssertionError(f"{msg} 期望 {b}, 实际 {a}")

def assert_true(cond, msg=""):
    if not cond:
        raise AssertionError(msg)

# ========== 1. 基础健康检查 ==========
print("\n=== 1. 健康检查 ===")

def test_health():
    r = requests.get(f"{BASE}/api/health")
    assert_eq(r.status_code, 200, "health status")
    assert_eq(r.json()["status"], "ok")

test("GET /api/health", test_health)

# ========== 2. 数据管理 ==========
print("\n=== 2. 数据管理 ===")

def test_clear():
    r = requests.delete(f"{BASE}/api/data/clear")
    assert_eq(r.status_code, 200)

test("DELETE /api/data/clear", test_clear)

def test_status_empty():
    r = requests.get(f"{BASE}/api/data/status")
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_eq(data["loaded"], False, "should be empty")
    assert_eq(data["total_records"], 0)

test("GET /api/data/status (空数据)", test_status_empty)

def test_sample():
    r = requests.post(f"{BASE}/api/data/sample")
    assert_eq(r.status_code, 200)
    assert_true(r.json()["count"] > 0, "should generate records")

test("POST /api/data/sample", test_sample)

def test_status_after_sample():
    r = requests.get(f"{BASE}/api/data/status")
    data = r.json()
    assert_eq(data["loaded"], True)
    assert_true(data["total_records"] > 0, "records > 0")

test("GET /api/data/status (有数据)", test_status_after_sample)

def test_preview():
    r = requests.get(f"{BASE}/api/data/preview")
    assert_eq(r.status_code, 200)
    rows = r.json()
    assert_true(len(rows) > 0, "should have rows")
    assert_true("日期" in rows[0], "should have 日期 column")
    assert_true("商品名称" in rows[0], "should have 商品名称 column")

test("GET /api/data/preview", test_preview)

# ========== 3. 文件上传与映射 ==========
print("\n=== 3. 文件上传与映射 ===")

def test_clear_before_upload():
    requests.delete(f"{BASE}/api/data/clear")

test("清空数据(上传前)", test_clear_before_upload)

UPLOAD_FILE = "C:/Users/35246/Desktop/软件综合实践/project/ceshi1.xlsx"
temp_id = None

def test_upload():
    global temp_id
    with open(UPLOAD_FILE, "rb") as f:
        r = requests.post(f"{BASE}/api/data/upload", files={"file": ("ceshi1.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert_eq(r.status_code, 200, "upload status")
    data = r.json()
    assert_true("temp_id" in data, "should have temp_id")
    assert_true(len(data["columns"]) > 0, "should have columns")
    assert_eq(data["row_count"], 150, "row count")
    assert_eq(data["filename"], "ceshi1.xlsx")
    temp_id = data["temp_id"]
    print(f"    → 列名: {data['columns']}")

test("POST /api/data/upload (ceshi1.xlsx)", test_upload)

def test_apply_mapping():
    mapping = {
        "日期": "日期",
        "商品名称": "商品名称",
        "品类": "品类",
        "销量": "销量",
        "销售额": "销售额",
        "单价": "单价"
    }
    r = requests.post(f"{BASE}/api/data/apply-mapping", json={"temp_id": temp_id, "mapping": mapping})
    assert_eq(r.status_code, 200, "mapping status")
    data = r.json()
    assert_true(data["count"] > 0, "imported count > 0")
    print(f"    → 导入 {data['count']} 条记录")

test("POST /api/data/apply-mapping", test_apply_mapping)

def test_preview_after_import():
    r = requests.get(f"{BASE}/api/data/preview")
    rows = r.json()
    assert_true(len(rows) > 0)
    row = rows[0]
    assert_true("日期" in row)
    assert_true("商品名称" in row)

test("GET /api/data/preview (导入后)", test_preview_after_import)

def test_status_after_import():
    r = requests.get(f"{BASE}/api/data/status")
    data = r.json()
    assert_eq(data["loaded"], True)
    assert_eq(data["total_records"], 150, "should be 150 records")

test("GET /api/data/status (导入后)", test_status_after_import)

# ========== 4. 看板 API ==========
print("\n=== 4. 看板 API ===")

def test_dashboard_metrics():
    r = requests.get(f"{BASE}/api/dashboard/metrics")
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true(len(data) > 0, "should have metrics")

test("GET /api/dashboard/metrics", test_dashboard_metrics)

def test_dashboard_trend():
    r = requests.get(f"{BASE}/api/dashboard/trend", params={"days": 7})
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true(len(data) > 0, "should have trend points")

test("GET /api/dashboard/trend", test_dashboard_trend)

def test_dashboard_category():
    r = requests.get(f"{BASE}/api/dashboard/category")
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true(len(data) > 0, "should have categories")

test("GET /api/dashboard/category", test_dashboard_category)

def test_dashboard_top():
    r = requests.get(f"{BASE}/api/dashboard/top", params={"n": 5})
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true(len(data) > 0, "should have top products")

test("GET /api/dashboard/top", test_dashboard_top)

def test_dashboard_table():
    r = requests.get(f"{BASE}/api/dashboard/table")
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true(len(data) > 0, "should have table rows")

test("GET /api/dashboard/table", test_dashboard_table)

# ========== 5. 对话分析 ==========
print("\n=== 5. 对话分析 ===")

session_id = None

def test_chat_send():
    global session_id
    r = requests.post(f"{BASE}/api/chat/send", json={"query": "本月总销售额是多少？"})
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true("session_id" in data, "should have session_id")
    assert_true("reply" in data, "should have reply")
    assert_true(len(data["reply"]["content"]) > 0, "reply should not be empty")
    session_id = data["session_id"]
    print(f"    → 回复: {data['reply']['content'][:60]}...")

test("POST /api/chat/send (销售额查询)", test_chat_send)

def test_chat_top5():
    r = requests.post(f"{BASE}/api/chat/send", json={"query": "帮我查看销量前5的商品", "session_id": session_id})
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true(len(data["reply"]["content"]) > 0)

test("POST /api/chat/send (Top5 查询)", test_chat_top5)

def test_chat_category():
    r = requests.post(f"{BASE}/api/chat/send", json={"query": "各品类的销售额占比是多少？", "session_id": session_id})
    assert_eq(r.status_code, 200)
    reply = r.json()["reply"]
    assert_true(reply["msg_type"] in ("text", "chart"), "msg_type valid")

test("POST /api/chat/send (品类占比)", test_chat_category)

def test_chat_trend():
    r = requests.post(f"{BASE}/api/chat/send", json={"query": "本月整体销量趋势如何？", "session_id": session_id})
    assert_eq(r.status_code, 200)

test("POST /api/chat/send (趋势分析)", test_chat_trend)

def test_chat_unknown():
    r = requests.post(f"{BASE}/api/chat/send", json={"query": "今天天气怎么样？", "session_id": session_id})
    assert_eq(r.status_code, 200)
    reply = r.json()["reply"]
    assert_true(len(reply["content"]) > 0, "should give fallback response")

test("POST /api/chat/send (无关问题)", test_chat_unknown)

def test_session_list():
    r = requests.get(f"{BASE}/api/chat/sessions")
    assert_eq(r.status_code, 200)
    sessions = r.json()
    assert_true(len(sessions) > 0, "should have sessions")

test("GET /api/chat/sessions", test_session_list)

def test_session_detail():
    r = requests.get(f"{BASE}/api/chat/sessions/{session_id}")
    assert_eq(r.status_code, 200)
    data = r.json()
    assert_true(len(data["messages"]) > 0, "should have messages")

test(f"GET /api/chat/sessions/{{id}}", test_session_detail)

# ========== 6. 异常处理 ==========
print("\n=== 6. 异常处理 ===")

def test_upload_bad_format():
    import io
    fake_file = io.BytesIO(b"this is not a valid file")
    r = requests.post(f"{BASE}/api/data/upload", files={"file": ("test.txt", fake_file, "text/plain")})
    assert_eq(r.status_code, 400, "should reject bad format")

test("POST /api/data/upload (错误格式)", test_upload_bad_format)

def test_apply_mapping_no_temp():
    r = requests.post(f"{BASE}/api/data/apply-mapping", json={"mapping": {}})
    assert_eq(r.status_code, 400, "should reject missing temp_id")

test("POST /api/data/apply-mapping (缺少temp_id)", test_apply_mapping_no_temp)

# ========== 汇总 ==========
print(f"\n{'='*40}")
print(f"测试结果: {passed} 通过, {failed} 失败, 共 {passed + failed} 项")
if failed == 0:
    print("ALL PASSED!")
else:
    print(f"{failed} FAILED")
sys.exit(0 if failed == 0 else 1)
