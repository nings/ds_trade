"""Binance交易机器人启动文件"""
import sys
from config import get_config
from trading import TradingBot
from utils import setup_logger


def main():
    """主函数"""
    # 设置日志
    setup_logger('trading_bot')

    try:
        # 获取Binance配置
        config = get_config('binance')

        # 创建交易机器人
        bot = TradingBot(config)

        # 初始化
        if not bot.initialize():
            sys.exit(1)

        # 运行
        bot.run()

    except KeyboardInterrupt:
        print("\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"程序异常退出: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
