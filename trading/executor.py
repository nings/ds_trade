"""交易执行器"""
import time
from typing import Dict, Any
from exchanges import BaseExchange
from trading.position import PositionManager
from config import TradingConfig, SIGNAL_BUY, SIGNAL_SELL, SIGNAL_HOLD
from utils import get_logger

logger = get_logger(__name__)


class TradeExecutor:
    """交易执行器"""

    def __init__(
        self,
        exchange: BaseExchange,
        position_manager: PositionManager,
        config: TradingConfig
    ):
        """
        初始化交易执行器

        Args:
            exchange: 交易所实例
            position_manager: 仓位管理器
            config: 交易配置
        """
        self.exchange = exchange
        self.position_manager = position_manager
        self.config = config

    def execute(
        self,
        signal_data: Dict[str, Any],
        price_data: Dict[str, Any]
    ) -> bool:
        """
        执行交易信号

        Args:
            signal_data: 交易信号数据
            price_data: 价格数据

        Returns:
            bool: 是否执行成功
        """
        signal = signal_data['signal']
        current_position = self.position_manager.get_position()

        logger.info("=" * 60)
        logger.info(f"交易信号: {signal}")
        logger.info(f"信心程度: {signal_data['confidence']}")
        logger.info(f"理由: {signal_data['reason']}")
        logger.info(f"止损: ${signal_data.get('stop_loss', 0):,.2f}")
        logger.info(f"止盈: ${signal_data.get('take_profit', 0):,.2f}")
        self.position_manager.display_position()
        logger.info("=" * 60)

        if self.config.test_mode:
            logger.info("测试模式 - 仅模拟交易")
            return True

        if signal == SIGNAL_BUY:
            return self._execute_buy(current_position)
        elif signal == SIGNAL_SELL:
            return self._execute_sell(current_position)
        elif signal == SIGNAL_HOLD:
            logger.info("建议观望，不执行交易")
            return True

        return False

    def _execute_buy(self, current_position) -> bool:
        """
        执行买入操作

        Args:
            current_position: 当前持仓

        Returns:
            bool: 是否成功
        """
        try:
            if current_position and current_position['side'] == 'short':
                # 平空仓
                logger.info("平空仓...")
                success = self.exchange.execute_buy(
                    current_position['size'],
                    reduce_only=True
                )
                if not success:
                    return False

                time.sleep(1)

                # 开多仓
                logger.info("开多仓...")
                success = self.exchange.execute_buy(
                    self.config.amount,
                    reduce_only=False
                )
                if not success:
                    return False

            elif not current_position or current_position['side'] == 'long':
                # 开多仓或加多仓
                if current_position:
                    logger.info("已有多仓，建议观望")
                    return True
                else:
                    logger.info("开多仓...")
                    success = self.exchange.execute_buy(
                        self.config.amount,
                        reduce_only=False
                    )
                    if not success:
                        return False

            # 更新持仓信息
            time.sleep(2)
            self.position_manager.update_position()
            self.position_manager.display_position()

            return True

        except Exception as e:
            logger.error(f"买入操作失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _execute_sell(self, current_position) -> bool:
        """
        执行卖出操作

        Args:
            current_position: 当前持仓

        Returns:
            bool: 是否成功
        """
        try:
            if current_position and current_position['side'] == 'long':
                # 平多仓
                logger.info("平多仓...")
                success = self.exchange.execute_sell(
                    current_position['size'],
                    reduce_only=True
                )
                if not success:
                    return False

                time.sleep(1)

                # 开空仓
                logger.info("开空仓...")
                success = self.exchange.execute_sell(
                    self.config.amount,
                    reduce_only=False
                )
                if not success:
                    return False

            elif not current_position or current_position['side'] == 'short':
                # 开空仓或加空仓
                if current_position:
                    logger.info("已有空仓，建议观望")
                    return True
                else:
                    logger.info("开空仓...")
                    success = self.exchange.execute_sell(
                        self.config.amount,
                        reduce_only=False
                    )
                    if not success:
                        return False

            # 更新持仓信息
            time.sleep(2)
            self.position_manager.update_position()
            self.position_manager.display_position()

            return True

        except Exception as e:
            logger.error(f"卖出操作失败: {e}")
            import traceback
            traceback.print_exc()
            return False
