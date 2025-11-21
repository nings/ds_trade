"""交易机器人主逻辑"""
import time
import schedule
from datetime import datetime
from exchanges import BaseExchange, create_exchange
from analyzers import DeepSeekAnalyzer
from trading.executor import TradeExecutor
from trading.position import PositionManager
from data import MarketData, PriceHistory
from config import TradingConfig
from utils import setup_logger, get_logger

logger = get_logger(__name__)


class TradingBot:
    """交易机器人"""

    def __init__(self, config: TradingConfig):
        """
        初始化交易机器人

        Args:
            config: 交易配置
        """
        self.config = config
        self.exchange: BaseExchange = create_exchange(config)
        self.position_manager = PositionManager(self.exchange)
        self.analyzer = DeepSeekAnalyzer(config)
        self.executor = TradeExecutor(
            self.exchange,
            self.position_manager,
            config
        )
        self.price_history = PriceHistory(
            max_size=config.price_history_limit
        )

    def initialize(self) -> bool:
        """
        初始化机器人

        Returns:
            bool: 是否成功
        """
        logger.info("=" * 60)
        logger.info(f"BTC/USDT {self.config.exchange_type.upper()} 自动交易机器人启动")
        logger.info("=" * 60)

        if self.config.test_mode:
            logger.info("当前为模拟模式，不会真实下单")
        else:
            logger.warning("实盘交易模式，请谨慎操作！")

        logger.info(f"交易周期: {self.config.timeframe}")
        logger.info(f"交易对: {self.config.symbol}")
        logger.info(f"杠杆倍数: {self.config.leverage}x")
        logger.info(f"交易数量: {self.config.amount} BTC")
        logger.info("=" * 60)

        # 初始化交易所
        if not self.exchange.initialize():
            logger.error("交易所初始化失败，程序退出")
            return False

        return True

    def run_once(self) -> None:
        """执行一次交易循环"""
        logger.info("\n" + "=" * 60)
        logger.info(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

        # 1. 获取K线数据
        ohlcv = self.exchange.fetch_ohlcv()
        if not ohlcv:
            logger.error("获取K线数据失败")
            return

        price_data = MarketData.process_ohlcv(
            ohlcv,
            self.config.timeframe
        )

        logger.info(f"BTC当前价格: ${price_data['price']:,.2f}")
        logger.info(f"数据周期: {self.config.timeframe}")
        logger.info(f"价格变化: {price_data['price_change']:+.2f}%")

        # 2. 添加到历史记录
        self.price_history.add(price_data)

        # 3. 更新持仓信息
        self.position_manager.update_position()

        # 4. 使用DeepSeek分析
        signal_data = self.analyzer.analyze(
            price_data,
            self.price_history,
            self.position_manager.get_position()
        )

        if not signal_data:
            logger.error("AI分析失败")
            return

        # 5. 执行交易
        self.executor.execute(signal_data, price_data)

    def run(self) -> None:
        """运行交易机器人"""
        # 根据时间周期设置执行频率
        if self.config.timeframe == '1h':
            schedule.every().hour.at(":01").do(self.run_once)
            logger.info("执行频率: 每小时一次")
        elif self.config.timeframe == '15m':
            schedule.every(15).minutes.do(self.run_once)
            logger.info("执行频率: 每15分钟一次")
        else:
            schedule.every().hour.at(":01").do(self.run_once)
            logger.info("执行频率: 每小时一次")

        # 立即执行一次
        logger.info("立即执行首次分析...")
        self.run_once()

        # 循环执行
        logger.info("\n进入主循环，等待定时执行...")
        while True:
            schedule.run_pending()
            time.sleep(1)
