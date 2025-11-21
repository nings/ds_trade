"""技术分析器"""
from typing import List, Dict, Any


class TechnicalAnalyzer:
    """技术分析工具类"""

    @staticmethod
    def calculate_sma(prices: List[float], period: int) -> float:
        """
        计算简单移动平均线

        Args:
            prices: 价格列表
            period: 周期

        Returns:
            float: SMA值
        """
        if len(prices) < period:
            return 0
        return sum(prices[-period:]) / period

    @staticmethod
    def calculate_ema(prices: List[float], period: int) -> float:
        """
        计算指数移动平均线

        Args:
            prices: 价格列表
            period: 周期

        Returns:
            float: EMA值
        """
        if len(prices) < period:
            return 0

        multiplier = 2 / (period + 1)
        ema = sum(prices[:period]) / period

        for price in prices[period:]:
            ema = (price - ema) * multiplier + ema

        return ema

    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        """
        计算相对强弱指标

        Args:
            prices: 价格列表
            period: 周期，默认14

        Returns:
            float: RSI值
        """
        if len(prices) < period + 1:
            return 50  # 默认中性值

        gains = []
        losses = []

        for i in range(1, len(prices)):
            change = prices[i] - prices[i - 1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))

        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period

        if avg_loss == 0:
            return 100

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    @staticmethod
    def detect_trend(prices: List[float], period: int = 5) -> str:
        """
        检测价格趋势

        Args:
            prices: 价格列表
            period: 周期

        Returns:
            str: 'up', 'down', 'sideways'
        """
        if len(prices) < period:
            return 'sideways'

        sma = sum(prices[-period:]) / period
        current_price = prices[-1]

        diff_percent = ((current_price - sma) / sma) * 100

        if diff_percent > 1:
            return 'up'
        elif diff_percent < -1:
            return 'down'
        else:
            return 'sideways'
