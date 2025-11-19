"""
多币种交易机器人 - 支持同时交易多个币种
"""

import os
import time
import schedule
from datetime import datetime
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from trading_bot_improved import (
    TradingBot, CONFIG, logger, ExchangeManager,
    AIAnalyzer, TradeDatabase, TelegramNotifier
)
import yaml


# 多币种配置
MULTI_SYMBOLS_CONFIG = {
    'BTC/USDT': {
        'amount': 0.001,
        'leverage': 10,
        'timeframe': '15m',
        'enabled': True
    },
    'ETH/USDT': {
        'amount': 0.01,
        'leverage': 10,
        'timeframe': '15m',
        'enabled': True
    },
    'SOL/USDT': {
        'amount': 0.1,
        'leverage': 5,
        'timeframe': '15m',
        'enabled': False  # 默认禁用
    },
}


class MultiSymbolTradingBot:
    """多币种交易机器人"""

    def __init__(self, symbols_config=None):
        """初始化多币种交易机器人"""
        self.symbols_config = symbols_config or MULTI_SYMBOLS_CONFIG

        # 过滤启用的交易对
        self.enabled_symbols = {
            symbol: config
            for symbol, config in self.symbols_config.items()
            if config.get('enabled', True)
        }

        logger.info(f"启用的交易对: {list(self.enabled_symbols.keys())}")

        # 共享组件
        self.db = TradeDatabase()
        self.telegram = TelegramNotifier()

        # 为每个交易对创建独立的交易机器人
        self.bots = {}
        self._initialize_bots()

    def _initialize_bots(self):
        """初始化各个交易对的机器人"""
        for symbol, config in self.enabled_symbols.items():
            try:
                logger.info(f"初始化 {symbol} 交易机器人...")

                # 临时修改全局配置
                original_config = CONFIG['trading'].copy()
                CONFIG['trading']['symbol'] = symbol
                CONFIG['trading']['amount'] = config['amount']
                CONFIG['trading']['leverage'] = config['leverage']
                CONFIG['trading']['timeframe'] = config['timeframe']

                # 创建交易机器人（简化版，只包含必要组件）
                bot = {
                    'symbol': symbol,
                    'config': config,
                    'exchange_manager': ExchangeManager(),
                    'ai_analyzer': AIAnalyzer(),
                    'last_trade_time': None
                }

                self.bots[symbol] = bot

                # 恢复原配置
                CONFIG['trading'].update(original_config)

                logger.info(f"✅ {symbol} 交易机器人初始化成功")

            except Exception as e:
                logger.error(f"❌ {symbol} 交易机器人初始化失败: {e}")

    def analyze_symbol(self, symbol):
        """分析单个交易对"""
        try:
            bot = self.bots[symbol]

            logger.info(f"\n分析 {symbol}...")

            # 获取市场数据
            price_data = bot['exchange_manager'].get_ohlcv()
            logger.info(f"{symbol} 当前价格: ${price_data['price']:,.2f}")

            # 获取当前持仓
            current_position = bot['exchange_manager'].get_current_position()

            # AI分析
            signal_data = bot['ai_analyzer'].analyze_market(price_data, current_position)

            if signal_data:
                logger.info(f"{symbol} 信号: {signal_data['signal']} ({signal_data['confidence']})")
                return {
                    'symbol': symbol,
                    'signal_data': signal_data,
                    'price_data': price_data,
                    'current_position': current_position,
                    'success': True
                }
            else:
                return {
                    'symbol': symbol,
                    'success': False,
                    'error': 'AI分析失败'
                }

        except Exception as e:
            logger.error(f"{symbol} 分析失败: {e}")
            return {
                'symbol': symbol,
                'success': False,
                'error': str(e)
            }

    def analyze_all_symbols_parallel(self):
        """并行分析所有交易对"""
        logger.info("\n" + "="*60)
        logger.info(f"开始并行分析 {len(self.enabled_symbols)} 个交易对")
        logger.info("="*60)

        results = {}

        # 使用线程池并行处理
        with ThreadPoolExecutor(max_workers=min(5, len(self.enabled_symbols))) as executor:
            # 提交所有任务
            future_to_symbol = {
                executor.submit(self.analyze_symbol, symbol): symbol
                for symbol in self.enabled_symbols.keys()
            }

            # 收集结果
            for future in as_completed(future_to_symbol):
                symbol = future_to_symbol[future]
                try:
                    result = future.result()
                    results[symbol] = result
                except Exception as e:
                    logger.error(f"{symbol} 处理异常: {e}")
                    results[symbol] = {
                        'symbol': symbol,
                        'success': False,
                        'error': str(e)
                    }

        return results

    def execute_trades(self, analysis_results):
        """执行交易"""
        logger.info("\n" + "="*60)
        logger.info("开始执行交易")
        logger.info("="*60)

        for symbol, result in analysis_results.items():
            if not result.get('success'):
                logger.warning(f"{symbol} 跳过交易: {result.get('error')}")
                continue

            signal_data = result['signal_data']

            if signal_data['signal'] == 'HOLD':
                logger.info(f"{symbol} 建议观望")
                continue

            try:
                self._execute_single_trade(symbol, result)
            except Exception as e:
                logger.error(f"{symbol} 交易执行失败: {e}")

    def _execute_single_trade(self, symbol, result):
        """执行单个交易对的交易"""
        bot = self.bots[symbol]
        signal_data = result['signal_data']
        price_data = result['price_data']
        current_position = result['current_position']

        logger.info(f"\n执行 {symbol} 交易:")
        logger.info(f"  信号: {signal_data['signal']}")
        logger.info(f"  信心: {signal_data['confidence']}")
        logger.info(f"  理由: {signal_data['reason']}")

        if CONFIG['trading']['test_mode']:
            logger.info(f"  [测试模式] 模拟执行 {signal_data['signal']}")
            return

        # 实际交易逻辑（简化）
        amount = bot['config']['amount']
        exchange_manager = bot['exchange_manager']

        try:
            if signal_data['signal'] == 'BUY':
                if current_position and current_position['side'] == 'short':
                    logger.info(f"  平空仓...")
                    exchange_manager.execute_order('buy', current_position['size'], {'reduceOnly': True})
                    time.sleep(1)

                logger.info(f"  开多仓...")
                exchange_manager.execute_order('buy', amount)

            elif signal_data['signal'] == 'SELL':
                if current_position and current_position['side'] == 'long':
                    logger.info(f"  平多仓...")
                    exchange_manager.execute_order('sell', current_position['size'], {'reduceOnly': True})
                    time.sleep(1)

                logger.info(f"  开空仓...")
                exchange_manager.execute_order('sell', amount)

            # 发送通知
            self.telegram.notify_trade(signal_data, price_data)

            # 保存记录
            self._save_trade_record(symbol, signal_data, price_data)

            logger.info(f"✅ {symbol} 交易执行成功")

        except Exception as e:
            logger.error(f"❌ {symbol} 交易执行失败: {e}")

    def _save_trade_record(self, symbol, signal_data, price_data):
        """保存交易记录"""
        trade_record = {
            'timestamp': price_data['timestamp'],
            'signal': f"{symbol}:{signal_data['signal']}",
            'price': price_data['price'],
            'amount': self.bots[symbol]['config']['amount'],
            'confidence': signal_data['confidence'],
            'reason': signal_data['reason'],
            'stop_loss': signal_data.get('stop_loss'),
            'take_profit': signal_data.get('take_profit'),
        }

        self.db.save_trade(trade_record)

    def run(self):
        """执行一次交易循环"""
        logger.info("\n" + "="*80)
        logger.info(f"多币种交易机器人执行 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*80)

        try:
            # 1. 并行分析所有交易对
            analysis_results = self.analyze_all_symbols_parallel()

            # 2. 显示分析结果
            self._print_analysis_summary(analysis_results)

            # 3. 执行交易
            self.execute_trades(analysis_results)

            logger.info("\n" + "="*80)
            logger.info("本轮交易循环完成")
            logger.info("="*80 + "\n")

        except Exception as e:
            logger.error(f"交易循环出错: {e}")

    def _print_analysis_summary(self, results):
        """打印分析摘要"""
        logger.info("\n" + "-"*60)
        logger.info("📊 分析结果摘要")
        logger.info("-"*60)

        for symbol, result in results.items():
            if result.get('success'):
                signal = result['signal_data']['signal']
                confidence = result['signal_data']['confidence']
                logger.info(f"{symbol:12} | {signal:6} | {confidence:8} | {result['signal_data']['reason'][:40]}")
            else:
                logger.info(f"{symbol:12} | ERROR  | {result.get('error', 'Unknown')}")

        logger.info("-"*60)


class CachedExchange:
    """带缓存的交易所接口"""

    def __init__(self, exchange_manager):
        self.exchange_manager = exchange_manager
        self.cache = {}
        self.cache_ttl = 60  # 缓存60秒

    def fetch_ohlcv_cached(self, symbol, timeframe, limit):
        """带缓存的K线数据获取"""
        from datetime import datetime, timedelta

        cache_key = f"{symbol}_{timeframe}_{limit}"

        if cache_key in self.cache:
            cached_data, timestamp = self.cache[cache_key]
            if datetime.now() - timestamp < timedelta(seconds=self.cache_ttl):
                logger.debug(f"使用缓存数据: {cache_key}")
                return cached_data

        # 缓存过期，重新获取
        data = self.exchange_manager.exchange.fetch_ohlcv(symbol, timeframe, limit)
        self.cache[cache_key] = (data, datetime.now())

        return data


def main():
    """主函数"""
    logger.info("="*80)
    logger.info("多币种自动交易机器人启动")
    logger.info("="*80)

    if CONFIG['trading']['test_mode']:
        logger.info("⚠️  当前为测试模式，不会真实下单")
    else:
        logger.warning("⚠️  实盘交易模式，请谨慎操作！")

    logger.info("="*80)

    try:
        # 创建多币种交易机器人
        bot = MultiSymbolTradingBot(MULTI_SYMBOLS_CONFIG)

        # 设置定时任务（统一使用15分钟）
        schedule.every(15).minutes.do(bot.run)
        logger.info("执行频率: 每15分钟一次")

        # 立即执行一次
        bot.run()

        # 循环执行
        logger.info("\n等待下次执行...\n")
        while True:
            schedule.run_pending()
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n用户中断，程序退出")
    except Exception as e:
        logger.error(f"程序异常: {e}")


if __name__ == "__main__":
    main()
