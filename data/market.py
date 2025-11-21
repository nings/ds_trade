"""市场数据处理"""
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd


class MarketData:
    """市场数据类"""

    @staticmethod
    def process_ohlcv(ohlcv: List[List], timeframe: str) -> Dict[str, Any]:
        """
        处理K线数据

        Args:
            ohlcv: OHLCV原始数据
            timeframe: 时间周期

        Returns:
            Dict[str, Any]: 处理后的市场数据
        """
        # 转换为DataFrame
        df = pd.DataFrame(
            ohlcv,
            columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
        )
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

        current_data = df.iloc[-1]
        previous_data = df.iloc[-2] if len(df) > 1 else current_data

        return {
            'price': current_data['close'],
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'high': current_data['high'],
            'low': current_data['low'],
            'volume': current_data['volume'],
            'timeframe': timeframe,
            'price_change': (
                (current_data['close'] - previous_data['close']) /
                previous_data['close']
            ) * 100,
            'kline_data': df[[
                'timestamp', 'open', 'high', 'low', 'close', 'volume'
            ]].tail(5).to_dict('records')
        }

    @staticmethod
    def format_kline_text(kline_data: List[Dict], timeframe: str) -> str:
        """
        格式化K线数据为文本

        Args:
            kline_data: K线数据列表
            timeframe: 时间周期

        Returns:
            str: 格式化后的K线文本
        """
        kline_text = f"【最近5根{timeframe}K线数据】\n"
        for i, kline in enumerate(kline_data):
            trend = "阳线" if kline['close'] > kline['open'] else "阴线"
            change = ((kline['close'] - kline['open']) / kline['open']) * 100
            kline_text += (
                f"K线{i + 1}: {trend} "
                f"开盘:{kline['open']:.2f} "
                f"收盘:{kline['close']:.2f} "
                f"涨跌:{change:+.2f}%\n"
            )
        return kline_text


class PriceHistory:
    """价格历史管理类"""

    def __init__(self, max_size: int = 20):
        """
        初始化价格历史

        Args:
            max_size: 最大历史记录数量
        """
        self.max_size = max_size
        self.history: List[Dict[str, Any]] = []

    def add(self, price_data: Dict[str, Any]) -> None:
        """
        添加价格数据

        Args:
            price_data: 价格数据字典
        """
        self.history.append(price_data)
        if len(self.history) > self.max_size:
            self.history.pop(0)

    def get_recent(self, n: int = 5) -> List[Dict[str, Any]]:
        """
        获取最近N条记录

        Args:
            n: 记录数量

        Returns:
            List[Dict[str, Any]]: 最近的价格数据列表
        """
        return self.history[-n:] if len(self.history) >= n else self.history

    def calculate_sma(self, period: int = 5) -> float:
        """
        计算简单移动平均线

        Args:
            period: 周期

        Returns:
            float: SMA值，如果数据不足返回0
        """
        if len(self.history) < period:
            return 0

        closes = [data['price'] for data in self.history[-period:]]
        return sum(closes) / len(closes)

    def get_size(self) -> int:
        """
        获取历史记录数量

        Returns:
            int: 历史记录数量
        """
        return len(self.history)
