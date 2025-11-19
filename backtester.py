"""
回测模块 - 用于测试交易策略在历史数据上的表现
"""

import pandas as pd
import ccxt
from datetime import datetime, timedelta
import json
import matplotlib.pyplot as plt
from trading_bot_improved import AIAnalyzer, TechnicalIndicators, CONFIG
import os
from dotenv import load_dotenv

load_dotenv()


class Backtester:
    """回测引擎"""

    def __init__(self, initial_balance=1000):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.position = None  # {'side': 'long/short', 'entry_price': float, 'size': float}
        self.trades = []
        self.equity_curve = []
        self.ai_analyzer = AIAnalyzer()

    def fetch_historical_data(self, symbol='BTC/USDT', timeframe='15m', days=30):
        """获取历史数据"""
        print(f"获取 {symbol} 的历史数据 ({days}天)...")

        exchange_type = CONFIG['trading'].get('exchange', 'binance')

        if exchange_type == 'binance':
            exchange = ccxt.binance({
                'options': {'defaultType': 'future'},
            })
        else:
            exchange = ccxt.okx({
                'options': {'defaultType': 'swap'},
            })

        # 计算需要的K线数量
        timeframe_minutes = {
            '1m': 1, '5m': 5, '15m': 15, '30m': 30,
            '1h': 60, '4h': 240, '1d': 1440
        }
        minutes_per_bar = timeframe_minutes.get(timeframe, 15)
        limit = min(int(days * 24 * 60 / minutes_per_bar), 1000)  # ccxt限制

        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

        print(f"获取了 {len(df)} 根K线数据")
        return df

    def run_backtest(self, df, strategy='ai'):
        """运行回测"""
        print(f"\n开始回测 (策略: {strategy})...")
        print(f"初始资金: ${self.initial_balance}")
        print(f"数据范围: {df['timestamp'].iloc[0]} 至 {df['timestamp'].iloc[-1]}")
        print("="*60)

        # 至少需要50根K线才能计算指标
        for i in range(50, len(df)):
            current_data = df.iloc[:i+1]
            current_bar = df.iloc[i]

            # 构建价格数据
            price_data = self._build_price_data(current_data, current_bar)

            # 获取交易信号
            signal_data = self._get_signal(price_data, strategy)

            if not signal_data:
                continue

            # 执行交易
            self._execute_backtest_trade(signal_data, price_data)

            # 记录权益曲线
            equity = self._calculate_equity(current_bar['close'])
            self.equity_curve.append({
                'timestamp': current_bar['timestamp'],
                'equity': equity
            })

        # 平仓所有持仓
        if self.position:
            self._close_position(df.iloc[-1]['close'], df.iloc[-1]['timestamp'])

        print("\n回测完成!")
        return self.get_backtest_results()

    def _build_price_data(self, df, current_bar):
        """构建价格数据"""
        previous_bar = df.iloc[-2] if len(df) > 1 else current_bar

        indicators = TechnicalIndicators.calculate_all_indicators(df)

        return {
            'price': current_bar['close'],
            'timestamp': current_bar['timestamp'].strftime('%Y-%m-%d %H:%M:%S'),
            'high': current_bar['high'],
            'low': current_bar['low'],
            'volume': current_bar['volume'],
            'timeframe': CONFIG['trading']['timeframe'],
            'price_change': ((current_bar['close'] - previous_bar['close']) / previous_bar['close']) * 100,
            'kline_data': df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].tail(5).to_dict('records'),
            'indicators': indicators,
            'df': df
        }

    def _get_signal(self, price_data, strategy):
        """获取交易信号"""
        if strategy == 'ai':
            # 使用AI策略
            signal = self.ai_analyzer.analyze_market(price_data, self.position)
            return signal
        elif strategy == 'simple_ma':
            # 简单均线策略
            return self._simple_ma_strategy(price_data)
        else:
            return None

    def _simple_ma_strategy(self, price_data):
        """简单均线交叉策略（示例）"""
        indicators = price_data['indicators']

        if not indicators.get('sma_5') or not indicators.get('sma_20'):
            return None

        sma_5 = indicators['sma_5']
        sma_20 = indicators['sma_20']
        price = price_data['price']

        signal = 'HOLD'
        reason = ""

        # 金叉：短期均线上穿长期均线
        if sma_5 > sma_20 and price > sma_5:
            signal = 'BUY'
            reason = "金叉信号，价格在均线上方"
        # 死叉：短期均线下穿长期均线
        elif sma_5 < sma_20 and price < sma_5:
            signal = 'SELL'
            reason = "死叉信号，价格在均线下方"
        else:
            signal = 'HOLD'
            reason = "无明确信号"

        # 简单的止损止盈（3%）
        stop_loss = price * 0.97 if signal == 'BUY' else price * 1.03
        take_profit = price * 1.06 if signal == 'BUY' else price * 0.94

        return {
            'signal': signal,
            'reason': reason,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'confidence': 'MEDIUM'
        }

    def _execute_backtest_trade(self, signal_data, price_data):
        """执行回测交易"""
        signal = signal_data['signal']
        price = price_data['price']
        timestamp = price_data['timestamp']

        # 交易金额
        trade_amount = CONFIG['trading']['amount']
        leverage = CONFIG['trading']['leverage']

        if signal == 'BUY':
            if self.position and self.position['side'] == 'short':
                # 平空仓
                pnl = self._close_position(price, timestamp)
                print(f"[{timestamp}] 平空仓 @ ${price:.2f}, 盈亏: ${pnl:.2f}")

            if not self.position:
                # 开多仓
                self.position = {
                    'side': 'long',
                    'entry_price': price,
                    'size': trade_amount,
                    'leverage': leverage,
                    'timestamp': timestamp
                }
                print(f"[{timestamp}] 开多仓 @ ${price:.2f}, {signal_data['reason']}")

        elif signal == 'SELL':
            if self.position and self.position['side'] == 'long':
                # 平多仓
                pnl = self._close_position(price, timestamp)
                print(f"[{timestamp}] 平多仓 @ ${price:.2f}, 盈亏: ${pnl:.2f}")

            if not self.position:
                # 开空仓
                self.position = {
                    'side': 'short',
                    'entry_price': price,
                    'size': trade_amount,
                    'leverage': leverage,
                    'timestamp': timestamp
                }
                print(f"[{timestamp}] 开空仓 @ ${price:.2f}, {signal_data['reason']}")

        # 检查止损止盈
        if self.position:
            self._check_stop_loss_take_profit(signal_data, price, timestamp)

    def _check_stop_loss_take_profit(self, signal_data, current_price, timestamp):
        """检查止损止盈"""
        if not self.position:
            return

        stop_loss = signal_data.get('stop_loss')
        take_profit = signal_data.get('take_profit')

        if self.position['side'] == 'long':
            # 多仓止损
            if stop_loss and current_price <= stop_loss:
                pnl = self._close_position(stop_loss, timestamp)
                print(f"[{timestamp}] 触发止损 @ ${stop_loss:.2f}, 盈亏: ${pnl:.2f}")
            # 多仓止盈
            elif take_profit and current_price >= take_profit:
                pnl = self._close_position(take_profit, timestamp)
                print(f"[{timestamp}] 触发止盈 @ ${take_profit:.2f}, 盈亏: ${pnl:.2f}")

        elif self.position['side'] == 'short':
            # 空仓止损
            if stop_loss and current_price >= stop_loss:
                pnl = self._close_position(stop_loss, timestamp)
                print(f"[{timestamp}] 触发止损 @ ${stop_loss:.2f}, 盈亏: ${pnl:.2f}")
            # 空仓止盈
            elif take_profit and current_price <= take_profit:
                pnl = self._close_position(take_profit, timestamp)
                print(f"[{timestamp}] 触发止盈 @ ${take_profit:.2f}, 盈亏: ${pnl:.2f}")

    def _close_position(self, exit_price, timestamp):
        """平仓"""
        if not self.position:
            return 0

        entry_price = self.position['entry_price']
        size = self.position['size']
        leverage = self.position['leverage']
        side = self.position['side']

        # 计算盈亏
        if side == 'long':
            price_change = (exit_price - entry_price) / entry_price
        else:  # short
            price_change = (entry_price - exit_price) / entry_price

        pnl = size * entry_price * leverage * price_change

        # 扣除手续费 (假设0.04%)
        fee = size * entry_price * 0.0004 * 2  # 开仓和平仓
        pnl -= fee

        # 更新余额
        self.balance += pnl

        # 记录交易
        self.trades.append({
            'entry_time': self.position['timestamp'],
            'exit_time': timestamp,
            'side': side,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'size': size,
            'leverage': leverage,
            'pnl': pnl,
            'balance_after': self.balance
        })

        self.position = None
        return pnl

    def _calculate_equity(self, current_price):
        """计算当前权益"""
        equity = self.balance

        if self.position:
            # 加上未实现盈亏
            entry_price = self.position['entry_price']
            size = self.position['size']
            leverage = self.position['leverage']
            side = self.position['side']

            if side == 'long':
                price_change = (current_price - entry_price) / entry_price
            else:
                price_change = (entry_price - current_price) / entry_price

            unrealized_pnl = size * entry_price * leverage * price_change
            equity += unrealized_pnl

        return equity

    def get_backtest_results(self):
        """获取回测结果"""
        if not self.trades:
            return {
                'error': '没有完成任何交易'
            }

        winning_trades = [t for t in self.trades if t['pnl'] > 0]
        losing_trades = [t for t in self.trades if t['pnl'] <= 0]

        total_pnl = sum(t['pnl'] for t in self.trades)
        total_return = (self.balance - self.initial_balance) / self.initial_balance * 100

        # 计算最大回撤
        max_drawdown = self._calculate_max_drawdown()

        # 计算夏普比率（简化版）
        sharpe_ratio = self._calculate_sharpe_ratio()

        results = {
            'initial_balance': self.initial_balance,
            'final_balance': self.balance,
            'total_pnl': total_pnl,
            'total_return': total_return,
            'total_trades': len(self.trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': len(winning_trades) / len(self.trades) * 100,
            'avg_win': sum(t['pnl'] for t in winning_trades) / len(winning_trades) if winning_trades else 0,
            'avg_loss': sum(t['pnl'] for t in losing_trades) / len(losing_trades) if losing_trades else 0,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'profit_factor': abs(sum(t['pnl'] for t in winning_trades) / sum(t['pnl'] for t in losing_trades)) if losing_trades and sum(t['pnl'] for t in losing_trades) != 0 else 0
        }

        return results

    def _calculate_max_drawdown(self):
        """计算最大回撤"""
        if not self.equity_curve:
            return 0

        peak = self.equity_curve[0]['equity']
        max_dd = 0

        for point in self.equity_curve:
            equity = point['equity']
            if equity > peak:
                peak = equity
            drawdown = (peak - equity) / peak
            if drawdown > max_dd:
                max_dd = drawdown

        return max_dd * 100

    def _calculate_sharpe_ratio(self):
        """计算夏普比率（简化版）"""
        if len(self.trades) < 2:
            return 0

        returns = [t['pnl'] / self.initial_balance for t in self.trades]
        avg_return = sum(returns) / len(returns)
        std_return = (sum((r - avg_return) ** 2 for r in returns) / len(returns)) ** 0.5

        if std_return == 0:
            return 0

        # 假设无风险利率为0
        sharpe = avg_return / std_return * (252 ** 0.5)  # 年化
        return sharpe

    def print_results(self, results):
        """打印回测结果"""
        if 'error' in results:
            print(f"\n错误: {results['error']}")
            return

        print("\n" + "="*60)
        print("📊 回测结果")
        print("="*60)
        print(f"初始资金: ${results['initial_balance']:.2f}")
        print(f"最终资金: ${results['final_balance']:.2f}")
        print(f"总盈亏: ${results['total_pnl']:.2f}")
        print(f"总收益率: {results['total_return']:.2f}%")
        print(f"-"*60)
        print(f"总交易次数: {results['total_trades']}")
        print(f"盈利次数: {results['winning_trades']}")
        print(f"亏损次数: {results['losing_trades']}")
        print(f"胜率: {results['win_rate']:.2f}%")
        print(f"平均盈利: ${results['avg_win']:.2f}")
        print(f"平均亏损: ${results['avg_loss']:.2f}")
        print(f"-"*60)
        print(f"最大回撤: {results['max_drawdown']:.2f}%")
        print(f"盈亏比: {results['profit_factor']:.2f}")
        print(f"夏普比率: {results['sharpe_ratio']:.2f}")
        print("="*60)

    def plot_equity_curve(self, save_path='backtest_equity_curve.png'):
        """绘制权益曲线"""
        if not self.equity_curve:
            print("没有权益数据可绘制")
            return

        timestamps = [point['timestamp'] for point in self.equity_curve]
        equity = [point['equity'] for point in self.equity_curve]

        plt.figure(figsize=(12, 6))
        plt.plot(timestamps, equity, label='权益曲线', linewidth=2)
        plt.axhline(y=self.initial_balance, color='r', linestyle='--', label='初始资金')
        plt.xlabel('时间')
        plt.ylabel('权益 (USDT)')
        plt.title('回测权益曲线')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()

        plt.savefig(save_path)
        print(f"\n权益曲线已保存到: {save_path}")

    def save_trades_to_csv(self, filename='backtest_trades.csv'):
        """保存交易记录到CSV"""
        if not self.trades:
            print("没有交易记录可保存")
            return

        df = pd.DataFrame(self.trades)
        df.to_csv(filename, index=False)
        print(f"交易记录已保存到: {filename}")


def main():
    """主函数 - 回测示例"""
    print("="*60)
    print("加密货币交易策略回测工具")
    print("="*60)

    # 创建回测器
    backtester = Backtester(initial_balance=1000)

    # 获取历史数据
    symbol = CONFIG['trading']['symbol']
    timeframe = CONFIG['trading']['timeframe']
    df = backtester.fetch_historical_data(symbol=symbol, timeframe=timeframe, days=30)

    # 运行回测（可选择策略：'ai' 或 'simple_ma'）
    print("\n选择策略:")
    print("1. AI策略 (使用DeepSeek分析)")
    print("2. 简单均线策略")

    choice = input("请选择 (1/2, 默认1): ").strip() or "1"

    if choice == "1":
        strategy = 'ai'
        print("\n使用AI策略进行回测...")
    else:
        strategy = 'simple_ma'
        print("\n使用简单均线策略进行回测...")

    results = backtester.run_backtest(df, strategy=strategy)

    # 打印结果
    backtester.print_results(results)

    # 保存结果
    backtester.save_trades_to_csv(f'backtest_trades_{strategy}.csv')

    # 绘制权益曲线
    try:
        backtester.plot_equity_curve(f'backtest_equity_{strategy}.png')
    except Exception as e:
        print(f"绘制权益曲线失败: {e}")


if __name__ == "__main__":
    main()
