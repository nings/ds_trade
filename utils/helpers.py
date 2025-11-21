"""辅助函数"""
import json
from typing import Optional, Dict, Any


def format_price(price: float) -> str:
    """
    格式化价格显示

    Args:
        price: 价格

    Returns:
        str: 格式化后的价格字符串
    """
    return f"${price:,.2f}"


def format_percentage(value: float) -> str:
    """
    格式化百分比显示

    Args:
        value: 百分比数值

    Returns:
        str: 格式化后的百分比字符串
    """
    return f"{value:+.2f}%"


def safe_json_parse(text: str) -> Optional[Dict[str, Any]]:
    """
    安全解析JSON字符串

    Args:
        text: 包含JSON的文本

    Returns:
        Optional[Dict[str, Any]]: 解析后的字典，失败返回None
    """
    try:
        # 查找JSON的开始和结束位置
        start_idx = text.find('{')
        end_idx = text.rfind('}') + 1

        if start_idx != -1 and end_idx != 0:
            json_str = text[start_idx:end_idx]
            return json.loads(json_str)
        else:
            return None
    except (json.JSONDecodeError, ValueError):
        return None
