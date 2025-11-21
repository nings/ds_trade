"""交易所基类"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
import ccxt
from config import TradingConfig
from utils import get_logger

logger = get_logger(__name__)


class BaseExchange(ABC):
    """交易所基类"""

    def __init__(self, config: TradingConfig):
        """
        初始化交易所

        Args:
            config: 交易配置
        """
        self.config = config
        self.exchange: Optional[ccxt.Exchange] = None

    @abstractmethod
    def _create_exchange_instance(self) -> ccxt.Exchange:
        """
        创建交易所实例（子类实现）

        Returns:
            ccxt.Exchange: 交易所实例
        """
        pass

    def initialize(self) -> bool:
        """
        初始化交易所

        Returns:
            bool: 是否成功
        """
        try:
            self.exchange = self._create_exchange_instance()
            self._setup_leverage()
            self._display_balance()
            return True
        except Exception as e:
            logger.error(f"交易所初始化失败: {e}")
            return False

    @abstractmethod
    def _setup_leverage(self) -> None:
        """设置杠杆（子类实现）"""
        pass

    def _display_balance(self) -> None:
        """显示账户余额"""
        try:
            balance = self.exchange.fetch_balance()
            usdt_balance = balance['USDT']['free']
            logger.info(f"当前USDT余额: {usdt_balance:.2f}")
        except Exception as e:
            logger.warning(f"获取余额失败: {e}")

    def fetch_ohlcv(self) -> Optional[List[List]]:
        """
        获取K线数据

        Returns:
            Optional[List[List]]: K线数据
        """
        try:
            return self.exchange.fetch_ohlcv(
                self.config.symbol,
                self.config.timeframe,
                limit=self.config.kline_limit
            )
        except Exception as e:
            logger.error(f"获取K线数据失败: {e}")
            return None

    @abstractmethod
    def fetch_position(self) -> Optional[Dict[str, Any]]:
        """
        获取当前持仓（子类实现）

        Returns:
            Optional[Dict[str, Any]]: 持仓信息
        """
        pass

    @abstractmethod
    def execute_buy(self, amount: float, reduce_only: bool = False) -> bool:
        """
        执行买入操作（子类实现）

        Args:
            amount: 数量
            reduce_only: 是否仅平仓

        Returns:
            bool: 是否成功
        """
        pass

    @abstractmethod
    def execute_sell(self, amount: float, reduce_only: bool = False) -> bool:
        """
        执行卖出操作（子类实现）

        Args:
            amount: 数量
            reduce_only: 是否仅平仓

        Returns:
            bool: 是否成功
        """
        pass
