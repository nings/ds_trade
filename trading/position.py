"""仓位管理"""
from typing import Optional, Dict, Any
from exchanges import BaseExchange
from utils import get_logger

logger = get_logger(__name__)


class PositionManager:
    """仓位管理器"""

    def __init__(self, exchange: BaseExchange):
        """
        初始化仓位管理器

        Args:
            exchange: 交易所实例
        """
        self.exchange = exchange
        self.current_position: Optional[Dict[str, Any]] = None

    def update_position(self) -> Optional[Dict[str, Any]]:
        """
        更新当前持仓信息

        Returns:
            Optional[Dict[str, Any]]: 持仓信息
        """
        self.current_position = self.exchange.fetch_position()
        return self.current_position

    def get_position(self) -> Optional[Dict[str, Any]]:
        """
        获取当前持仓

        Returns:
            Optional[Dict[str, Any]]: 持仓信息
        """
        return self.current_position

    def has_position(self) -> bool:
        """
        是否有持仓

        Returns:
            bool: 是否有持仓
        """
        return self.current_position is not None

    def is_long(self) -> bool:
        """
        是否为多头持仓

        Returns:
            bool: 是否为多头
        """
        return (
            self.current_position is not None and
            self.current_position['side'] == 'long'
        )

    def is_short(self) -> bool:
        """
        是否为空头持仓

        Returns:
            bool: 是否为空头
        """
        return (
            self.current_position is not None and
            self.current_position['side'] == 'short'
        )

    def get_position_size(self) -> float:
        """
        获取持仓数量

        Returns:
            float: 持仓数量
        """
        if not self.current_position:
            return 0
        return self.current_position.get('size', 0)

    def display_position(self) -> None:
        """显示持仓信息"""
        if not self.current_position:
            logger.info("当前无持仓")
        else:
            logger.info(
                f"当前持仓: {self.current_position['side']}仓, "
                f"数量: {self.current_position['size']}, "
                f"入场价: {self.current_position.get('entry_price', 0):.2f}, "
                f"未实现盈亏: {self.current_position.get('unrealized_pnl', 0):.2f}USDT"
            )
