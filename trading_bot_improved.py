"""
改进版加密货币自动交易机器人
包含完整的风险管理、日志系统、数据库记录等功能
"""

import os
import time
import schedule
from openai import OpenAI
import ccxt
import pandas as pd
from datetime import datetime, timedelta
import json
from dotenv import load_dotenv
import logging
from logging.handlers import RotatingFileHandler
import sqlite3
from functools import wraps
import traceback
import requests
import yaml

# 加载环境变量
load_dotenv()


# ==================== 配置管理 ====================
class ConfigManager:
    """配置管理器"""

    @staticmethod
    def load_config(config_path='config.yaml'):
        """加载配置文件"""
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        else:
            # 返回默认配置
            return ConfigManager.get_default_config()

    @staticmethod
    def get_default_config():
        """获取默认配置"""
        return {
            'trading': {
                'symbol': 'BTC/USDT',
                'amount': 0.001,
                'leverage': 10,
                'timeframe': '15m',
                'test_mode': True,  # 默认测试模式
                'exchange': 'binance'  # binance 或 okx
            },
            'risk_management': {
                'max_position_value': 1000,
                'max_daily_trades': 20,
                'max_daily_loss': 100,
                'max_drawdown': 0.2,
                'risk_per_trade': 0.02,
                'max_consecutive_losses': 3,
                'cooldown_period': 3600  # 秒
            },
            'notifications': {
                'enable_telegram': False,
                'telegram_bot_token': '',
                'telegram_chat_id': ''
            },
            'logging': {
                'level': 'INFO',
                'max_file_size': 10485760,  # 10MB
                'backup_count': 5
            }
        }


# 加载配置
CONFIG = ConfigManager.load_config()


# ==================== 日志系统 ====================
class LoggerSetup:
    """日志系统配置"""

    @staticmethod
    def setup_logger(name='trading_bot'):
        """配置日志系统"""
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, CONFIG['logging']['level']))

        # 确保logs目录存在
        os.makedirs('logs', exist_ok=True)

        # 文件处理器（自动轮换）
        file_handler = RotatingFileHandler(
            'logs/trading_bot.log',
            maxBytes=CONFIG['logging']['max_file_size'],
            backupCount=CONFIG['logging']['backup_count']
        )
        file_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        )

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(
            logging.Formatter('%(levelname)s - %(message)s')
        )

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        return logger


logger = LoggerSetup.setup_logger()


# ==================== 数据库管理 ====================
class TradeDatabase:
    """交易记录数据库"""

    def __init__(self, db_path='data/trades.db'):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.create_tables()

    def create_tables(self):
        """创建数据库表"""
        # 交易记录表
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                signal TEXT NOT NULL,
                side TEXT,
                price REAL,
                amount REAL,
                confidence TEXT,
                reason TEXT,
                stop_loss REAL,
                take_profit REAL,
                pnl REAL,
                balance_after REAL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 性能统计表
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS daily_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE,
                total_trades INTEGER DEFAULT 0,
                winning_trades INTEGER DEFAULT 0,
                losing_trades INTEGER DEFAULT 0,
                total_pnl REAL DEFAULT 0,
                max_drawdown REAL DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 创建索引
        self.conn.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON trades(timestamp)')
        self.conn.execute('CREATE INDEX IF NOT EXISTS idx_signal ON trades(signal)')
        self.conn.execute('CREATE INDEX IF NOT EXISTS idx_date ON daily_stats(date)')

        self.conn.commit()
        logger.info("数据库初始化完成")

    def save_trade(self, trade_data):
        """保存交易记录"""
        try:
            self.conn.execute('''
                INSERT INTO trades
                (timestamp, signal, side, price, amount, confidence, reason, stop_loss, take_profit, pnl, balance_after)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trade_data.get('timestamp'),
                trade_data.get('signal'),
                trade_data.get('side'),
                trade_data.get('price'),
                trade_data.get('amount'),
                trade_data.get('confidence'),
                trade_data.get('reason'),
                trade_data.get('stop_loss'),
                trade_data.get('take_profit'),
                trade_data.get('pnl'),
                trade_data.get('balance_after')
            ))
            self.conn.commit()
            logger.info("交易记录已保存到数据库")
        except Exception as e:
            logger.error(f"保存交易记录失败: {e}")

    def get_today_trades(self):
        """获取今日交易记录"""
        today = datetime.now().strftime('%Y-%m-%d')
        cursor = self.conn.execute(
            "SELECT * FROM trades WHERE DATE(timestamp) = ?",
            (today,)
        )
        return cursor.fetchall()

    def get_statistics(self, days=30):
        """获取统计数据"""
        since_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        cursor = self.conn.execute(
            "SELECT * FROM trades WHERE DATE(timestamp) >= ?",
            (since_date,)
        )
        trades = cursor.fetchall()

        if not trades:
            return {}

        winning_trades = [t for t in trades if t[10] and t[10] > 0]  # pnl > 0
        losing_trades = [t for t in trades if t[10] and t[10] < 0]  # pnl < 0

        return {
            'total_trades': len(trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': len(winning_trades) / len(trades) * 100 if trades else 0,
            'total_pnl': sum(t[10] for t in trades if t[10])
        }


# ==================== Telegram通知 ====================
class TelegramNotifier:
    """Telegram通知服务"""

    def __init__(self):
        self.enabled = CONFIG['notifications']['enable_telegram']
        self.bot_token = CONFIG['notifications'].get('telegram_bot_token', '')
        self.chat_id = CONFIG['notifications'].get('telegram_chat_id', '')
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}" if self.bot_token else None

    def send_message(self, message):
        """发送Telegram消息"""
        if not self.enabled or not self.base_url:
            return

        try:
            url = f"{self.base_url}/sendMessage"
            data = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': 'Markdown'
            }
            response = requests.post(url, data=data, timeout=10)
            return response.json()
        except Exception as e:
            logger.warning(f"发送Telegram通知失败: {e}")

    def notify_trade(self, signal_data, price_data):
        """交易通知"""
        message = f"""
🤖 *交易信号*

📊 币种: {CONFIG['trading']['symbol']}
💰 价格: ${price_data['price']:,.2f}
📈 信号: {signal_data['signal']}
💪 信心: {signal_data['confidence']}
📝 理由: {signal_data['reason']}
🛡️ 止损: ${signal_data.get('stop_loss', 0):,.2f}
🎯 止盈: ${signal_data.get('take_profit', 0):,.2f}
        """
        self.send_message(message)

    def notify_error(self, error_msg):
        """错误通知"""
        message = f"❌ *交易错误*\n\n{error_msg}"
        self.send_message(message)


# ==================== 工具函数 ====================
def retry_on_failure(max_retries=3, delay=5):
    """重试装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt < max_retries - 1:
                        logger.warning(f"⚠️ {func.__name__} 尝试 {attempt + 1}/{max_retries} 失败: {e}")
                        time.sleep(delay)
                    else:
                        logger.error(f"❌ {func.__name__} 所有重试均失败: {e}")
                        raise
        return wrapper
    return decorator


def validate_api_keys():
    """验证所有必需的API密钥"""
    exchange_type = CONFIG['trading']['exchange']

    required_keys = ['DEEPSEEK_API_KEY']

    if exchange_type == 'binance':
        required_keys.extend(['BINANCE_API_KEY', 'BINANCE_SECRET'])
    elif exchange_type == 'okx':
        required_keys.extend(['OKX_API_KEY', 'OKX_SECRET', 'OKX_PASSWORD'])

    missing_keys = [key for key in required_keys if not os.getenv(key)]

    if missing_keys:
        error_msg = f"缺少必需的API密钥: {', '.join(missing_keys)}"
        logger.error(error_msg)
        raise ValueError(error_msg)

    logger.info("✅ API密钥验证通过")
    return True


# ==================== 风险管理 ====================
class DrawdownProtection:
    """最大回撤保护"""

    def __init__(self):
        self.initial_balance = None
        self.peak_balance = None
        self.max_drawdown = CONFIG['risk_management']['max_drawdown']

    def check_drawdown(self, current_balance):
        """检查是否触发最大回撤保护"""
        if self.initial_balance is None:
            self.initial_balance = current_balance
            self.peak_balance = current_balance
            return False

        self.peak_balance = max(self.peak_balance, current_balance)
        drawdown = (self.peak_balance - current_balance) / self.peak_balance

        if drawdown >= self.max_drawdown:
            logger.error(f"🛑 触发最大回撤保护！当前回撤: {drawdown*100:.2f}%")
            return True

        return False


class CooldownManager:
    """交易冷静期管理"""

    def __init__(self):
        self.consecutive_losses = 0
        self.last_trade_time = None
        self.max_losses = CONFIG['risk_management']['max_consecutive_losses']
        self.cooldown_period = CONFIG['risk_management']['cooldown_period']

    def record_trade(self, pnl):
        """记录交易结果"""
        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0

        self.last_trade_time = datetime.now()

    def can_trade(self):
        """检查是否可以交易"""
        if self.consecutive_losses >= self.max_losses:
            if self.last_trade_time:
                time_since_last = (datetime.now() - self.last_trade_time).total_seconds()
                if time_since_last < self.cooldown_period:
                    remaining = self.cooldown_period - time_since_last
                    logger.warning(f"😴 冷静期中，还需等待 {int(remaining)} 秒")
                    return False
                else:
                    # 冷静期结束，重置计数
                    self.consecutive_losses = 0

        return True


class RiskManager:
    """综合风险管理器"""

    def __init__(self, db):
        self.db = db
        self.max_daily_trades = CONFIG['risk_management']['max_daily_trades']
        self.max_daily_loss = CONFIG['risk_management']['max_daily_loss']

    def check_daily_limits(self):
        """检查每日限制"""
        today_trades = self.db.get_today_trades()

        # 检查交易次数
        if len(today_trades) >= self.max_daily_trades:
            logger.warning(f"⚠️ 已达到每日最大交易次数: {self.max_daily_trades}")
            return False

        # 检查每日亏损
        daily_pnl = sum(t[10] for t in today_trades if t[10])
        if daily_pnl <= -self.max_daily_loss:
            logger.warning(f"⚠️ 已达到每日最大亏损: {self.max_daily_loss} USDT")
            return False

        return True

    def calculate_position_size(self, balance, entry_price, stop_loss_price):
        """根据风险比例计算仓位大小"""
        risk_amount = balance * CONFIG['risk_management']['risk_per_trade']

        if stop_loss_price and entry_price:
            price_diff = abs(entry_price - stop_loss_price)
            if price_diff > 0:
                position_size = risk_amount / price_diff
                return min(position_size, CONFIG['trading']['amount'])

        return CONFIG['trading']['amount']


# ==================== 技术指标计算 ====================
class TechnicalIndicators:
    """技术指标计算"""

    @staticmethod
    def calculate_rsi(prices, period=14):
        """计算RSI指标"""
        if len(prices) < period + 1:
            return None

        prices_series = pd.Series(prices)
        delta = prices_series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else None

    @staticmethod
    def calculate_macd(prices):
        """计算MACD指标"""
        if len(prices) < 26:
            return None, None, None

        prices_series = pd.Series(prices)
        ema_12 = prices_series.ewm(span=12, adjust=False).mean()
        ema_26 = prices_series.ewm(span=26, adjust=False).mean()
        macd = ema_12 - ema_26
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal

        return macd.iloc[-1], signal.iloc[-1], histogram.iloc[-1]

    @staticmethod
    def calculate_bollinger_bands(prices, period=20):
        """计算布林带"""
        if len(prices) < period:
            return None, None, None

        prices_series = pd.Series(prices)
        sma = prices_series.rolling(window=period).mean()
        std = prices_series.rolling(window=period).std()
        upper = sma + (std * 2)
        lower = sma - (std * 2)

        return upper.iloc[-1], sma.iloc[-1], lower.iloc[-1]

    @staticmethod
    def calculate_all_indicators(df):
        """计算所有技术指标"""
        closes = df['close'].tolist()

        indicators = {
            'rsi': TechnicalIndicators.calculate_rsi(closes),
            'sma_5': sum(closes[-5:]) / 5 if len(closes) >= 5 else None,
            'sma_20': sum(closes[-20:]) / 20 if len(closes) >= 20 else None,
        }

        # MACD
        macd, macd_signal, macd_hist = TechnicalIndicators.calculate_macd(closes)
        indicators['macd'] = macd
        indicators['macd_signal'] = macd_signal
        indicators['macd_histogram'] = macd_hist

        # 布林带
        bb_upper, bb_middle, bb_lower = TechnicalIndicators.calculate_bollinger_bands(closes)
        indicators['bb_upper'] = bb_upper
        indicators['bb_middle'] = bb_middle
        indicators['bb_lower'] = bb_lower

        return indicators


# ==================== 交易所接口 ====================
class ExchangeManager:
    """交易所管理器"""

    def __init__(self):
        self.exchange = self.initialize_exchange()
        self.symbol = CONFIG['trading']['symbol']
        self.leverage = CONFIG['trading']['leverage']

    def initialize_exchange(self):
        """初始化交易所"""
        exchange_type = CONFIG['trading']['exchange']

        if exchange_type == 'binance':
            exchange = ccxt.binance({
                'options': {'defaultType': 'future'},
                'apiKey': os.getenv('BINANCE_API_KEY'),
                'secret': os.getenv('BINANCE_SECRET'),
            })
        elif exchange_type == 'okx':
            exchange = ccxt.okx({
                'options': {'defaultType': 'swap'},
                'apiKey': os.getenv('OKX_API_KEY'),
                'secret': os.getenv('OKX_SECRET'),
                'password': os.getenv('OKX_PASSWORD'),
            })
        else:
            raise ValueError(f"不支持的交易所: {exchange_type}")

        logger.info(f"✅ 交易所初始化完成: {exchange_type}")
        return exchange

    @retry_on_failure(max_retries=3, delay=5)
    def setup_exchange(self):
        """设置交易所参数"""
        try:
            # 设置杠杆
            if CONFIG['trading']['exchange'] == 'binance':
                self.exchange.set_leverage(self.leverage, self.symbol)
            else:  # okx
                self.exchange.set_leverage(
                    self.leverage,
                    self.symbol,
                    {'mgnMode': 'cross'}
                )

            logger.info(f"设置杠杆倍数: {self.leverage}x")

            # 获取余额
            balance = self.exchange.fetch_balance()
            usdt_balance = balance['USDT']['free']
            logger.info(f"当前USDT余额: {usdt_balance:.2f}")

            return True, usdt_balance
        except Exception as e:
            logger.error(f"交易所设置失败: {e}")
            raise

    @retry_on_failure(max_retries=3, delay=5)
    def get_ohlcv(self):
        """获取K线数据"""
        try:
            timeframe = CONFIG['trading']['timeframe']
            ohlcv = self.exchange.fetch_ohlcv(self.symbol, timeframe, limit=50)

            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

            current_data = df.iloc[-1]
            previous_data = df.iloc[-2] if len(df) > 1 else current_data

            # 计算技术指标
            indicators = TechnicalIndicators.calculate_all_indicators(df)

            return {
                'price': current_data['close'],
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'high': current_data['high'],
                'low': current_data['low'],
                'volume': current_data['volume'],
                'timeframe': timeframe,
                'price_change': ((current_data['close'] - previous_data['close']) / previous_data['close']) * 100,
                'kline_data': df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].tail(5).to_dict('records'),
                'indicators': indicators,
                'df': df
            }
        except Exception as e:
            logger.error(f"获取K线数据失败: {e}")
            raise

    @retry_on_failure(max_retries=3, delay=5)
    def get_current_position(self):
        """获取当前持仓"""
        try:
            positions = self.exchange.fetch_positions([self.symbol])

            # 标准化符号
            if CONFIG['trading']['exchange'] == 'binance':
                normalized_symbol = 'BTC/USDT:USDT'
            else:
                normalized_symbol = self.symbol

            for pos in positions:
                if pos['symbol'] == normalized_symbol:
                    contracts = 0

                    if 'positionAmt' in pos.get('info', {}):
                        contracts = abs(float(pos['info']['positionAmt']))
                    elif 'contracts' in pos and pos['contracts']:
                        contracts = float(pos['contracts'])

                    if contracts > 0:
                        side = 'long' if pos.get('side') == 'long' else 'short'
                        if 'positionAmt' in pos.get('info', {}):
                            position_amt = float(pos['info']['positionAmt'])
                            side = 'long' if position_amt > 0 else 'short'

                        return {
                            'side': side,
                            'size': contracts,
                            'entry_price': float(pos.get('entryPrice', 0)),
                            'unrealized_pnl': float(pos.get('unrealizedPnl', 0)),
                            'symbol': pos['symbol']
                        }

            return None
        except Exception as e:
            logger.error(f"获取持仓失败: {e}")
            return None

    def set_stop_loss_take_profit(self, position, signal_data):
        """设置止损止盈订单"""
        if CONFIG['trading']['test_mode']:
            logger.info("测试模式 - 跳过设置止损止盈")
            return

        try:
            stop_loss = signal_data.get('stop_loss')
            take_profit = signal_data.get('take_profit')

            if not stop_loss or not take_profit:
                logger.warning("止损或止盈价格缺失，跳过设置")
                return

            # 设置止损订单
            self.exchange.create_order(
                symbol=self.symbol,
                type='stop_market',
                side='sell' if position['side'] == 'long' else 'buy',
                amount=position['size'],
                params={
                    'stopPrice': stop_loss,
                    'reduceOnly': True
                }
            )
            logger.info(f"✅ 已设置止损: {stop_loss}")

            # 设置止盈订单
            self.exchange.create_order(
                symbol=self.symbol,
                type='take_profit_market',
                side='sell' if position['side'] == 'long' else 'buy',
                amount=position['size'],
                params={
                    'stopPrice': take_profit,
                    'reduceOnly': True
                }
            )
            logger.info(f"✅ 已设置止盈: {take_profit}")

        except Exception as e:
            logger.error(f"❌ 设置止损止盈失败: {e}")

    def execute_order(self, side, amount, params=None):
        """执行订单"""
        if CONFIG['trading']['test_mode']:
            logger.info(f"测试模式 - 模拟 {side} 订单: {amount}")
            return None

        try:
            if side == 'buy':
                order = self.exchange.create_market_buy_order(self.symbol, amount, params or {})
            else:
                order = self.exchange.create_market_sell_order(self.symbol, amount, params or {})

            logger.info(f"✅ 订单执行成功: {side} {amount}")
            return order
        except Exception as e:
            logger.error(f"❌ 订单执行失败: {e}")
            raise


# ==================== AI分析 ====================
class AIAnalyzer:
    """AI市场分析器"""

    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv('DEEPSEEK_API_KEY'),
            base_url="https://api.deepseek.com"
        )
        self.price_history = []
        self.signal_history = []

    def analyze_market(self, price_data, current_position=None):
        """使用DeepSeek分析市场"""
        # 添加到历史记录
        self.price_history.append(price_data)
        if len(self.price_history) > 50:
            self.price_history.pop(0)

        # 构建分析提示词
        prompt = self._build_analysis_prompt(price_data, current_position)

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                stream=False
            )

            # 解析JSON响应
            result = response.choices[0].message.content
            signal_data = self._parse_response(result)

            if signal_data:
                signal_data['timestamp'] = price_data['timestamp']
                self.signal_history.append(signal_data)
                if len(self.signal_history) > 30:
                    self.signal_history.pop(0)

            return signal_data

        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            return None

    def _get_system_prompt(self):
        """获取系统提示词"""
        timeframe = CONFIG['trading']['timeframe']
        return f"""你是一位专业的量化交易分析师，专注于{timeframe}周期的技术分析。

分析原则：
1. 客观分析市场数据，不受情绪影响
2. 严格遵循技术分析规则
3. 优先考虑风险管理，而非追求高收益
4. 当市场不确定时，选择HOLD而非强行交易
5. 止损止盈设置应基于技术支撑阻力位

交易哲学：
- 保护本金是第一要务
- 只在高确定性机会时交易
- 小亏大赚，控制风险收益比
- 只在HIGH confidence时给出BUY/SELL信号
- 风险收益比至少1:2"""

    def _build_analysis_prompt(self, price_data, current_position):
        """构建分析提示词"""
        indicators = price_data['indicators']

        # K线数据
        kline_text = f"【最近5根{price_data['timeframe']}K线数据】\n"
        for i, kline in enumerate(price_data['kline_data']):
            trend = "阳线" if kline['close'] > kline['open'] else "阴线"
            change = ((kline['close'] - kline['open']) / kline['open']) * 100
            kline_text += f"K线{i + 1}: {trend} 开盘:{kline['open']:.2f} 收盘:{kline['close']:.2f} 涨跌:{change:+.2f}%\n"

        # 技术指标
        indicator_text = "【技术指标】\n"
        if indicators.get('rsi'):
            indicator_text += f"RSI(14): {indicators['rsi']:.2f}"
            if indicators['rsi'] > 70:
                indicator_text += " (超买)\n"
            elif indicators['rsi'] < 30:
                indicator_text += " (超卖)\n"
            else:
                indicator_text += " (中性)\n"

        if indicators.get('sma_5'):
            indicator_text += f"5周期均线: {indicators['sma_5']:.2f}\n"
            price_vs_sma = ((price_data['price'] - indicators['sma_5']) / indicators['sma_5']) * 100
            indicator_text += f"价格相对均线: {price_vs_sma:+.2f}%\n"

        if indicators.get('macd') is not None:
            indicator_text += f"MACD: {indicators['macd']:.2f}, Signal: {indicators['macd_signal']:.2f}\n"

        if indicators.get('bb_upper'):
            indicator_text += f"布林带: 上轨{indicators['bb_upper']:.2f}, 中轨{indicators['bb_middle']:.2f}, 下轨{indicators['bb_lower']:.2f}\n"

        # 持仓信息
        position_text = "无持仓"
        if current_position:
            position_text = f"{current_position['side']}仓, 数量: {current_position['size']}, 盈亏: {current_position['unrealized_pnl']:.2f}USDT"

        # 上次信号
        signal_text = ""
        if self.signal_history:
            last_signal = self.signal_history[-1]
            signal_text = f"\n【上次交易信号】\n信号: {last_signal.get('signal')}\n信心: {last_signal.get('confidence')}"

        prompt = f"""
请按以下步骤进行系统分析：

{kline_text}

{indicator_text}

【当前行情】
- 当前价格: ${price_data['price']:,.2f}
- 时间: {price_data['timestamp']}
- 本K线最高: ${price_data['high']:,.2f}
- 本K线最低: ${price_data['low']:,.2f}
- 本K线成交量: {price_data['volume']:.2f} BTC
- 价格变化: {price_data['price_change']:+.2f}%
- 当前持仓: {position_text}

{signal_text}

## 分析要求

1. **趋势分析**
   - 短期趋势（最近5根K线）
   - 中期趋势（价格相对均线）
   - 趋势强度

2. **支撑阻力位**
   - 关键支撑位
   - 关键阻力位
   - 当前位置

3. **风险评估**
   - 市场波动率
   - 当前风险等级: HIGH/MEDIUM/LOW

4. **交易决策**
   基于以上分析，给出交易信号和理由。

注意：
- 只在HIGH confidence时给出BUY/SELL信号
- 不确定时果断选择HOLD
- 止损距离不应超过3%
- 风险收益比至少1:2

返回JSON格式：
{{
    "signal": "BUY|SELL|HOLD",
    "reason": "具体理由（简要）",
    "stop_loss": 具体价格,
    "take_profit": 具体价格,
    "confidence": "HIGH|MEDIUM|LOW",
    "risk_reward_ratio": 数值
}}
"""
        return prompt

    def _parse_response(self, result):
        """解析AI响应"""
        try:
            start_idx = result.find('{')
            end_idx = result.rfind('}') + 1

            if start_idx != -1 and end_idx != 0:
                json_str = result[start_idx:end_idx]
                signal_data = json.loads(json_str)
                return signal_data
            else:
                logger.error(f"无法解析JSON: {result}")
                return None
        except Exception as e:
            logger.error(f"解析AI响应失败: {e}")
            return None


# ==================== 性能追踪 ====================
class PerformanceTracker:
    """性能统计追踪"""

    def __init__(self, db):
        self.db = db
        self.trades = []

    def add_trade(self, trade):
        """添加交易记录"""
        self.trades.append(trade)

    def get_statistics(self):
        """获取统计数据"""
        stats = self.db.get_statistics(days=30)
        return stats

    def print_dashboard(self):
        """打印统计面板"""
        stats = self.get_statistics()

        if not stats or stats.get('total_trades', 0) == 0:
            logger.info("暂无交易数据")
            return

        logger.info("\n" + "="*60)
        logger.info("📊 交易统计面板 (最近30天)")
        logger.info("="*60)
        logger.info(f"总交易次数: {stats['total_trades']}")
        logger.info(f"盈利次数: {stats['winning_trades']}")
        logger.info(f"亏损次数: {stats['losing_trades']}")
        logger.info(f"胜率: {stats['win_rate']:.2f}%")
        logger.info(f"总盈亏: {stats['total_pnl']:.2f} USDT")
        logger.info("="*60 + "\n")


# ==================== 主交易机器人 ====================
class TradingBot:
    """主交易机器人"""

    def __init__(self):
        # 验证API密钥
        validate_api_keys()

        # 初始化组件
        self.db = TradeDatabase()
        self.exchange_manager = ExchangeManager()
        self.ai_analyzer = AIAnalyzer()
        self.telegram = TelegramNotifier()
        self.risk_manager = RiskManager(self.db)
        self.drawdown_protection = DrawdownProtection()
        self.cooldown_manager = CooldownManager()
        self.performance_tracker = PerformanceTracker(self.db)

        # 设置交易所
        success, balance = self.exchange_manager.setup_exchange()
        if success:
            self.drawdown_protection.check_drawdown(balance)

    def run(self):
        """执行一次交易循环"""
        logger.info("\n" + "="*60)
        logger.info(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)

        try:
            # 1. 风险检查
            if not self.pre_trade_checks():
                return

            # 2. 获取市场数据
            price_data = self.exchange_manager.get_ohlcv()
            logger.info(f"BTC当前价格: ${price_data['price']:,.2f}")
            logger.info(f"价格变化: {price_data['price_change']:+.2f}%")

            # 3. 获取当前持仓
            current_position = self.exchange_manager.get_current_position()
            if current_position:
                logger.info(f"当前持仓: {current_position['side']} {current_position['size']}, 盈亏: {current_position['unrealized_pnl']:.2f} USDT")

            # 4. AI分析
            signal_data = self.ai_analyzer.analyze_market(price_data, current_position)

            if not signal_data:
                logger.warning("AI分析失败，跳过本次交易")
                return

            logger.info(f"交易信号: {signal_data['signal']}")
            logger.info(f"信心程度: {signal_data['confidence']}")
            logger.info(f"理由: {signal_data['reason']}")

            # 5. 执行交易
            if signal_data['signal'] != 'HOLD':
                self.execute_trade(signal_data, price_data, current_position)
            else:
                logger.info("建议观望，不执行交易")

            # 6. 显示统计
            self.performance_tracker.print_dashboard()

        except Exception as e:
            error_msg = f"交易循环出错: {e}\n{traceback.format_exc()}"
            logger.error(error_msg)
            self.telegram.notify_error(error_msg)

    def pre_trade_checks(self):
        """交易前检查"""
        # 检查冷静期
        if not self.cooldown_manager.can_trade():
            return False

        # 检查每日限制
        if not self.risk_manager.check_daily_limits():
            return False

        # 检查回撤保护
        try:
            balance = self.exchange_manager.exchange.fetch_balance()
            current_balance = balance['USDT']['free']
            if self.drawdown_protection.check_drawdown(current_balance):
                logger.error("触发最大回撤保护，停止交易")
                self.telegram.notify_error("触发最大回撤保护，已停止交易")
                return False
        except Exception as e:
            logger.error(f"获取余额失败: {e}")

        return True

    def execute_trade(self, signal_data, price_data, current_position):
        """执行交易"""
        try:
            amount = CONFIG['trading']['amount']

            if signal_data['signal'] == 'BUY':
                self.execute_buy(signal_data, amount, current_position)
            elif signal_data['signal'] == 'SELL':
                self.execute_sell(signal_data, amount, current_position)

            # 通知
            self.telegram.notify_trade(signal_data, price_data)

            # 保存记录
            self.save_trade_record(signal_data, price_data)

            # 更新持仓并设置止损止盈
            time.sleep(2)
            new_position = self.exchange_manager.get_current_position()
            if new_position:
                self.exchange_manager.set_stop_loss_take_profit(new_position, signal_data)

        except Exception as e:
            error_msg = f"交易执行失败: {e}"
            logger.error(error_msg)
            self.telegram.notify_error(error_msg)

    def execute_buy(self, signal_data, amount, current_position):
        """执行买入"""
        if current_position and current_position['side'] == 'short':
            logger.info("平空仓...")
            if CONFIG['trading']['exchange'] == 'binance':
                self.exchange_manager.execute_order('buy', current_position['size'], {'posSide': 'short'})
            else:
                self.exchange_manager.execute_order('buy', current_position['size'], {'reduceOnly': True})
            time.sleep(1)

        if not current_position or current_position['side'] == 'short':
            logger.info("开多仓...")
            if CONFIG['trading']['exchange'] == 'binance':
                self.exchange_manager.execute_order('buy', amount, {'posSide': 'long'})
            else:
                self.exchange_manager.execute_order('buy', amount)

    def execute_sell(self, signal_data, amount, current_position):
        """执行卖出"""
        if current_position and current_position['side'] == 'long':
            logger.info("平多仓...")
            if CONFIG['trading']['exchange'] == 'binance':
                self.exchange_manager.execute_order('sell', current_position['size'], {'posSide': 'long'})
            else:
                self.exchange_manager.execute_order('sell', current_position['size'], {'reduceOnly': True})
            time.sleep(1)

        if not current_position or current_position['side'] == 'long':
            logger.info("开空仓...")
            if CONFIG['trading']['exchange'] == 'binance':
                self.exchange_manager.execute_order('sell', amount, {'posSide': 'short'})
            else:
                self.exchange_manager.execute_order('sell', amount)

    def save_trade_record(self, signal_data, price_data):
        """保存交易记录"""
        try:
            balance = self.exchange_manager.exchange.fetch_balance()
            current_balance = balance['USDT']['free']
        except:
            current_balance = 0

        trade_record = {
            'timestamp': price_data['timestamp'],
            'signal': signal_data['signal'],
            'price': price_data['price'],
            'amount': CONFIG['trading']['amount'],
            'confidence': signal_data['confidence'],
            'reason': signal_data['reason'],
            'stop_loss': signal_data.get('stop_loss'),
            'take_profit': signal_data.get('take_profit'),
            'balance_after': current_balance
        }

        self.db.save_trade(trade_record)


# ==================== 主程序 ====================
def main():
    """主函数"""
    logger.info("="*60)
    logger.info("BTC/USDT 自动交易机器人启动成功！(改进版)")
    logger.info("="*60)

    if CONFIG['trading']['test_mode']:
        logger.info("⚠️  当前为测试模式，不会真实下单")
    else:
        logger.warning("⚠️  实盘交易模式，请谨慎操作！")

    logger.info(f"交易所: {CONFIG['trading']['exchange']}")
    logger.info(f"交易对: {CONFIG['trading']['symbol']}")
    logger.info(f"交易周期: {CONFIG['trading']['timeframe']}")
    logger.info(f"杠杆倍数: {CONFIG['trading']['leverage']}x")
    logger.info("="*60)

    # 创建交易机器人
    try:
        bot = TradingBot()

        # 设置定时任务
        timeframe = CONFIG['trading']['timeframe']
        if timeframe == '1h':
            schedule.every().hour.at(":01").do(bot.run)
            logger.info("执行频率: 每小时一次")
        elif timeframe == '15m':
            schedule.every(15).minutes.do(bot.run)
            logger.info("执行频率: 每15分钟一次")
        elif timeframe == '5m':
            schedule.every(5).minutes.do(bot.run)
            logger.info("执行频率: 每5分钟一次")
        else:
            schedule.every().hour.at(":01").do(bot.run)
            logger.info("执行频率: 每小时一次（默认）")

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
        logger.error(f"程序异常: {e}\n{traceback.format_exc()}")


if __name__ == "__main__":
    main()
