import json
import urllib.error
import urllib.request

from ..config import settings


def enhance_recommendations(query: str, data_context: dict, base_advice: list[dict]) -> str | None:
    """调用 DeepSeek 对规则建议进行总结增强；未配置密钥时自动跳过。"""
    if not settings.deepseek_enabled:
        return None

    messages = [
        {
            "role": "system",
            "content": (
                "你是销售数据分析系统中的经营顾问。请基于给定数据和规则建议，"
                "输出中文、简洁、可执行的经营建议。不要编造未提供的数据。"
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {
                    "用户问题": query,
                    "数据摘要": data_context,
                    "规则建议": base_advice,
                    "输出要求": "用 3-5 条编号建议回答，每条包含依据和行动建议。",
                },
                ensure_ascii=False,
            ),
        },
    ]

    payload = {
        "model": settings.DEEPSEEK_MODEL,
        "messages": messages,
        "stream": False,
        "thinking": {"type": "disabled"},
        "temperature": 0.3,
    }

    request = urllib.request.Request(
        f"{settings.DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=settings.DEEPSEEK_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
        return None

    choices = result.get("choices") or []
    if not choices:
        return None
    message = choices[0].get("message") or {}
    content = message.get("content")
    return content.strip() if content else None


def polish_chat_reply(query: str, intent: str, base_reply: str, data_context: dict | None = None) -> str | None:
    """用 DeepSeek 优化普通分析回复表达；所有数值仍以本地计算结果为准。"""
    if not settings.deepseek_enabled:
        return None

    messages = [
        {
            "role": "system",
            "content": (
                "你是销售数据分析系统中的对话助手。请基于系统已经计算好的结果改写回复，"
                "让表达更自然、更有分析感。禁止修改、重算或编造任何数值；必须保留原始结论中的关键数字。"
                "不要原样照抄系统计算结果；可以补充一句简短解读或下一步建议，但不要新增未提供的数值。"
                "回复保持简洁，通常不超过 120 字。"
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {
                    "用户问题": query,
                    "意图": intent,
                    "系统计算结果": base_reply,
                    "补充数据": data_context or {},
                    "输出要求": (
                        "直接给用户回复，不要解释你如何改写。必须换一种说法，不能逐字复述系统计算结果；"
                        "请以“数据显示，”或“从当前数据看，”开头。"
                    ),
                },
                ensure_ascii=False,
            ),
        },
    ]

    payload = {
        "model": settings.DEEPSEEK_MODEL,
        "messages": messages,
        "stream": False,
        "thinking": {"type": "disabled"},
        "temperature": 0.2,
        "max_tokens": 220,
    }

    request = urllib.request.Request(
        f"{settings.DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=settings.DEEPSEEK_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
        return None

    choices = result.get("choices") or []
    if not choices:
        return None
    message = choices[0].get("message") or {}
    content = message.get("content")
    return content.strip() if content else None
