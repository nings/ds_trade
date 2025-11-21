"""配置管理模块"""
from .settings import TradingConfig, get_config
from .constants import (
    BINANCE_EXCHANGE,
    OKX_EXCHANGE,
    SIGNAL_BUY,
    SIGNAL_SELL,
    SIGNAL_HOLD,
    CONFIDENCE_HIGH,
    CONFIDENCE_MEDIUM,
    CONFIDENCE_LOW
)

__all__ = [
    'TradingConfig',
    'get_config',
    'BINANCE_EXCHANGE',
    'OKX_EXCHANGE',
    'SIGNAL_BUY',
    'SIGNAL_SELL',
    'SIGNAL_HOLD',
    'CONFIDENCE_HIGH',
    'CONFIDENCE_MEDIUM',
    'CONFIDENCE_LOW'
]
