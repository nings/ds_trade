"""交易所工厂"""
from typing import Optional
from .base import BaseExchange
from .binance import BinanceExchange
from .okx import OKXExchange
from config import TradingConfig


def create_exchange(config: TradingConfig) -> Optional[BaseExchange]:
    """
    创建交易所实例

    Args:
        config: 交易配置

    Returns:
        Optional[BaseExchange]: 交易所实例
    """
    if config.exchange_type.lower() == 'binance':
        return BinanceExchange(config)
    elif config.exchange_type.lower() == 'okx':
        return OKXExchange(config)
    else:
        raise ValueError(f"不支持的交易所类型: {config.exchange_type}")
