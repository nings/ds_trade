"""Binance交易所实现"""
from typing import Optional, Dict, Any
import time
import ccxt
from .base import BaseExchange
from config import TradingConfig
from utils import get_logger

logger = get_logger(__name__)


class BinanceExchange(BaseExchange):
    """Binance交易所"""

    def _create_exchange_instance(self) -> ccxt.Exchange:
        """创建Binance交易所实例"""
        return ccxt.binance({
            'options': {'defaultType': 'future'},
            'apiKey': self.config.exchange_api_key,
            'secret': self.config.exchange_secret,
        })

    def _setup_leverage(self) -> None:
        """设置杠杆"""
        try:
            self.exchange.set_leverage(
                self.config.leverage,
                self.config.symbol
            )
            logger.info(f"设置杠杆倍数: {self.config.leverage}x")
        except Exception as e:
            logger.error(f"设置杠杆失败: {e}")

    def fetch_position(self) -> Optional[Dict[str, Any]]:
        """获取当前持仓"""
        try:
            positions = self.exchange.fetch_positions([self.config.symbol])

            # Binance使用 BTC/USDT:USDT 格式
            normalized_symbol = 'BTC/USDT:USDT'

            for pos in positions:
                if pos['symbol'] == normalized_symbol:
                    # 获取持仓数量
                    position_amt = 0
                    if 'positionAmt' in pos.get('info', {}):
                        position_amt = float(pos['info']['positionAmt'])
                    elif 'contracts' in pos:
                        contracts = float(pos['contracts'])
                        if pos.get('side') == 'short':
                            position_amt = -contracts
                        else:
                            position_amt = contracts

                    if position_amt != 0:
                        side = 'long' if position_amt > 0 else 'short'
                        return {
                            'side': side,
                            'size': abs(position_amt),
                            'entry_price': float(pos.get('entryPrice', 0)),
                            'unrealized_pnl': float(pos.get('unrealizedPnl', 0)),
                            'position_amt': position_amt,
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
            params = {'posSide': 'short' if reduce_only else 'long'}
            self.exchange.create_market_buy_order(
                self.config.symbol,
                amount,
                params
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
            params = {'posSide': 'long' if reduce_only else 'short'}
            self.exchange.create_market_sell_order(
                self.config.symbol,
                amount,
                params
            )
            logger.info(f"卖出订单执行成功: {amount} BTC")
            return True
        except Exception as e:
            logger.error(f"卖出订单失败: {e}")
            import traceback
            traceback.print_exc()
            return False
