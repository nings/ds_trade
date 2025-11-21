"""交易配置管理"""
import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class TradingConfig:
    """交易配置类"""
    # 交易所配置
    exchange_type: str  # 'binance' or 'okx'

    # API密钥
    deepseek_api_key: str
    exchange_api_key: str
    exchange_secret: str
    exchange_password: Optional[str] = None  # OKX需要

    # 交易参数
    symbol: str = 'BTC/USDT'
    amount: float = 0.001  # 交易数量
    leverage: int = 10  # 杠杆倍数
    timeframe: str = '15m'  # K线周期
    test_mode: bool = False  # 测试模式

    # 历史数据限制
    price_history_limit: int = 20
    signal_history_limit: int = 30
    kline_limit: int = 10  # 获取K线数量


def get_config(exchange_type: str = 'binance') -> TradingConfig:
    """
    根据交易所类型获取配置

    Args:
        exchange_type: 交易所类型 ('binance' or 'okx')

    Returns:
        TradingConfig: 交易配置对象
    """
    deepseek_api_key = os.getenv('DEEPSEEK_API_KEY')
    if not deepseek_api_key:
        raise ValueError("未找到 DEEPSEEK_API_KEY 环境变量")

    if exchange_type.lower() == 'binance':
        api_key = os.getenv('BINANCE_API_KEY')
        secret = os.getenv('BINANCE_SECRET')

        if not api_key or not secret:
            raise ValueError("未找到 Binance API 密钥")

        return TradingConfig(
            exchange_type='binance',
            deepseek_api_key=deepseek_api_key,
            exchange_api_key=api_key,
            exchange_secret=secret,
            symbol='BTC/USDT',
            amount=0.001,
            leverage=10,
            timeframe='15m',
            test_mode=os.getenv('TEST_MODE', 'False').lower() == 'true'
        )

    elif exchange_type.lower() == 'okx':
        api_key = os.getenv('OKX_API_KEY')
        secret = os.getenv('OKX_SECRET')
        password = os.getenv('OKX_PASSWORD')

        if not api_key or not secret or not password:
            raise ValueError("未找到 OKX API 密钥")

        return TradingConfig(
            exchange_type='okx',
            deepseek_api_key=deepseek_api_key,
            exchange_api_key=api_key,
            exchange_secret=secret,
            exchange_password=password,
            symbol='BTC/USDT:USDT',
            amount=0.01,
            leverage=10,
            timeframe='15m',
            test_mode=os.getenv('TEST_MODE', 'False').lower() == 'true'
        )

    else:
        raise ValueError(f"不支持的交易所类型: {exchange_type}")
