"""OKX交易所实现"""
from typing import Optional, Dict, Any
import time
import ccxt
from .base import BaseExchange
from config import TradingConfig
from utils import get_logger

logger = get_logger(__name__)


class OKXExchange(BaseExchange):
    """OKX交易所"""

    def _create_exchange_instance(self) -> ccxt.Exchange:
        """创建OKX交易所实例"""
        return ccxt.okx({
            'options': {
                'defaultType': 'swap',  # OKX使用swap表示永续合约
            },
            'apiKey': self.config.exchange_api_key,
            'secret': self.config.exchange_secret,
            'password': self.config.exchange_password,
        })

    def _setup_leverage(self) -> None:
        """设置杠杆"""
        try:
            self.exchange.set_leverage(
                self.config.leverage,
                self.config.symbol,
                {'mgnMode': 'cross'}  # 全仓模式，也可用'isolated'逐仓
            )
            logger.info(f"设置杠杆倍数: {self.config.leverage}x")
        except Exception as e:
            logger.error(f"设置杠杆失败: {e}")

    def fetch_position(self) -> Optional[Dict[str, Any]]:
        """获取当前持仓"""
        try:
            positions = self.exchange.fetch_positions([self.config.symbol])

            for pos in positions:
                if pos['symbol'] == self.config.symbol:
                    contracts = float(pos['contracts']) if pos['contracts'] else 0

                    if contracts > 0:
                        return {
                            'side': pos['side'],  # 'long' or 'short'
                            'size': contracts,
                            'entry_price': float(pos['entryPrice']) if pos['entryPrice'] else 0,
                            'unrealized_pnl': float(pos['unrealizedPnl']) if pos['unrealizedPnl'] else 0,
                            'leverage': float(pos['leverage']) if pos['leverage'] else self.config.leverage,
                            'symbol': pos['symbol']
                        }

            return None

        except Exception as e:
            logger.error(f"获取持仓失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def execute_buy(self, amount: float, reduce_only: bool = False) -> bool:
        """执行买入操作"""
        try:
            params = {'tag': 'f1ee03b510d5SUDE'}
            if reduce_only:
                params['reduceOnly'] = True

            self.exchange.create_market_order(
                self.config.symbol,
                'buy',
                amount,
                params=params
            )
            logger.info(f"买入订单执行成功: {amount} BTC")
            return True
        except Exception as e:
            logger.error(f"买入订单失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def execute_sell(self, amount: float, reduce_only: bool = False) -> bool:
        """执行卖出操作"""
        try:
            params = {'tag': 'f1ee03b510d5SUDE'}
            if reduce_only:
                params['reduceOnly'] = True

            self.exchange.create_market_order(
                self.config.symbol,
                'sell',
                amount,
                params=params
            )
            logger.info(f"卖出订单执行成功: {amount} BTC")
            return True
        except Exception as e:
            logger.error(f"卖出订单失败: {e}")
            import traceback
            traceback.print_exc()
            return False
