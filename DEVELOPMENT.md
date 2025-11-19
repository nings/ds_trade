# 🔧 开发文档

DS Trade 加密货币自动交易机器人 - 开发者指南

---

## 目录

1. [架构设计](#架构设计)
2. [代码结构](#代码结构)
3. [核心模块详解](#核心模块详解)
4. [API文档](#api文档)
5. [开发指南](#开发指南)
6. [测试指南](#测试指南)
7. [部署指南](#部署指南)
8. [贡献指南](#贡献指南)

---

## 架构设计

### 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    Trading Bot                          │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  │
│  │   Config     │  │   Logger     │  │  Database   │  │
│  │   Manager    │  │   Setup      │  │  Manager    │  │
│  └──────────────┘  └──────────────┘  └─────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │           Exchange Manager                       │  │
│  │  - API Connection                                │  │
│  │  - Order Execution                               │  │
│  │  - Position Management                           │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │           AI Analyzer                            │  │
│  │  - DeepSeek Integration                          │  │
│  │  - Technical Indicators                          │  │
│  │  - Signal Generation                             │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │           Risk Manager                           │  │
│  │  - Drawdown Protection                           │  │
│  │  - Cooldown Manager                              │  │
│  │  - Position Sizing                               │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │           Notification System                    │  │
│  │  - Telegram Notifier                             │  │
│  │  - Alert Manager                                 │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
           │                    │                   │
           ▼                    ▼                   ▼
    ┌──────────┐         ┌──────────┐       ┌──────────┐
    │ Binance  │         │   OKX    │       │ DeepSeek │
    │   API    │         │   API    │       │   API    │
    └──────────┘         └──────────┘       └──────────┘
```

### 数据流

```
1. 定时触发 (Schedule)
   ↓
2. 获取市场数据 (ExchangeManager.get_ohlcv)
   ↓
3. 计算技术指标 (TechnicalIndicators)
   ↓
4. AI分析 (AIAnalyzer.analyze_market)
   ↓
5. 风险检查 (RiskManager + DrawdownProtection + CooldownManager)
   ↓
6. 执行交易 (ExchangeManager.execute_order)
   ↓
7. 设置止损止盈 (ExchangeManager.set_stop_loss_take_profit)
   ↓
8. 记录数据 (TradeDatabase.save_trade)
   ↓
9. 发送通知 (TelegramNotifier)
```

### 设计模式

#### 1. 单例模式
```python
class ConfigManager:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = ConfigManager()
        return cls._instance
```

#### 2. 装饰器模式
```python
@retry_on_failure(max_retries=3, delay=5)
def get_ohlcv():
    # 自动重试逻辑
    pass
```

#### 3. 策略模式
```python
class Strategy:
    def analyze(self, data):
        raise NotImplementedError

class AIStrategy(Strategy):
    def analyze(self, data):
        return ai_analyzer.analyze_market(data)

class SimpleMAStrategy(Strategy):
    def analyze(self, data):
        return simple_ma_analysis(data)
```

---

## 代码结构

### 项目目录树

```
ds_trade/
├── trading_bot_improved.py      # 主程序（改进版）
├── multi_symbol_bot.py          # 多币种交易版本
├── backtester.py                # 回测工具
├── deepseek.py                  # 原始版本（币安）
├── deepseek_ok版本.py           # 原始版本（OKX）
│
├── config.yaml                  # 配置文件
├── .env                         # API密钥（需创建）
├── .env.example                 # 环境变量示例
├── requirements.txt             # Python依赖
│
├── IMPROVEMENT_SUGGESTIONS.md   # 改进建议
├── USER_GUIDE.md               # 用户指南
├── DEVELOPMENT.md              # 开发文档（本文件）
├── README.md                   # 项目说明
│
├── logs/                        # 日志目录
│   └── trading_bot.log         # 主日志文件
│
├── data/                        # 数据目录
│   └── trades.db               # SQLite数据库
│
└── tests/                       # 测试目录（待创建）
    ├── __init__.py
    ├── test_risk_manager.py
    ├── test_ai_analyzer.py
    └── test_exchange_manager.py
```

### 主程序模块结构

**trading_bot_improved.py** (1050+ 行)

```python
# 1. 配置管理 (行 25-70)
class ConfigManager
    - load_config()
    - get_default_config()

# 2. 日志系统 (行 75-110)
class LoggerSetup
    - setup_logger()

# 3. 数据库管理 (行 115-200)
class TradeDatabase
    - create_tables()
    - save_trade()
    - get_today_trades()
    - get_statistics()

# 4. 通知系统 (行 205-260)
class TelegramNotifier
    - send_message()
    - notify_trade()
    - notify_error()

# 5. 工具函数 (行 265-300)
- retry_on_failure()
- validate_api_keys()

# 6. 风险管理 (行 305-430)
class DrawdownProtection
class CooldownManager
class RiskManager

# 7. 技术指标 (行 435-520)
class TechnicalIndicators
    - calculate_rsi()
    - calculate_macd()
    - calculate_bollinger_bands()
    - calculate_all_indicators()

# 8. 交易所接口 (行 525-750)
class ExchangeManager
    - initialize_exchange()
    - setup_exchange()
    - get_ohlcv()
    - get_current_position()
    - set_stop_loss_take_profit()
    - execute_order()

# 9. AI分析器 (行 755-900)
class AIAnalyzer
    - analyze_market()
    - _get_system_prompt()
    - _build_analysis_prompt()
    - _parse_response()

# 10. 性能追踪 (行 905-950)
class PerformanceTracker
    - add_trade()
    - get_statistics()
    - print_dashboard()

# 11. 主交易机器人 (行 955-1030)
class TradingBot
    - run()
    - pre_trade_checks()
    - execute_trade()
    - save_trade_record()

# 12. 主程序入口 (行 1035-1050)
def main()
```

---

## 核心模块详解

### 1. ConfigManager - 配置管理器

**功能**: 加载和管理配置文件

**配置文件格式** (config.yaml):
```yaml
trading:
  exchange: binance
  symbol: "BTC/USDT"
  amount: 0.001
  leverage: 10
  timeframe: "15m"
  test_mode: true

risk_management:
  max_position_value: 1000
  max_daily_trades: 20
  max_daily_loss: 100
  max_drawdown: 0.2
  risk_per_trade: 0.02
  max_consecutive_losses: 3
  cooldown_period: 3600

notifications:
  enable_telegram: false
  telegram_bot_token: ""
  telegram_chat_id: ""

logging:
  level: "INFO"
  max_file_size: 10485760
  backup_count: 5
```

**关键方法**:
```python
@staticmethod
def load_config(config_path='config.yaml') -> dict
    """
    加载YAML配置文件
    Returns: 配置字典
    """

@staticmethod
def get_default_config() -> dict
    """
    获取默认配置
    Returns: 默认配置字典
    """
```

---

### 2. TradeDatabase - 数据库管理器

**功能**: SQLite数据库管理，存储交易记录和统计

**数据库表结构**:

#### trades 表
```sql
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,           -- 交易时间
    signal TEXT NOT NULL,              -- 交易信号 (BUY/SELL/HOLD)
    side TEXT,                         -- 方向 (long/short)
    price REAL,                        -- 价格
    amount REAL,                       -- 数量
    confidence TEXT,                   -- 信心程度
    reason TEXT,                       -- 理由
    stop_loss REAL,                    -- 止损价
    take_profit REAL,                  -- 止盈价
    pnl REAL,                         -- 盈亏
    balance_after REAL,               -- 交易后余额
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_timestamp ON trades(timestamp);
CREATE INDEX idx_signal ON trades(signal);
```

#### daily_stats 表
```sql
CREATE TABLE daily_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL UNIQUE,         -- 日期
    total_trades INTEGER DEFAULT 0,    -- 总交易次数
    winning_trades INTEGER DEFAULT 0,  -- 盈利次数
    losing_trades INTEGER DEFAULT 0,   -- 亏损次数
    total_pnl REAL DEFAULT 0,         -- 总盈亏
    max_drawdown REAL DEFAULT 0,      -- 最大回撤
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_date ON daily_stats(date);
```

**关键方法**:
```python
def save_trade(self, trade_data: dict) -> None
    """
    保存交易记录
    Args:
        trade_data: 包含交易信息的字典
    """

def get_today_trades(self) -> list
    """
    获取今日交易记录
    Returns: 交易记录列表
    """

def get_statistics(self, days: int = 30) -> dict
    """
    获取统计数据
    Args:
        days: 统计天数
    Returns: 统计信息字典
    """
```

---

### 3. ExchangeManager - 交易所管理器

**功能**: 统一的交易所接口，支持币安和OKX

**交易所配置**:

#### 币安 (Binance)
```python
exchange = ccxt.binance({
    'options': {'defaultType': 'future'},
    'apiKey': os.getenv('BINANCE_API_KEY'),
    'secret': os.getenv('BINANCE_SECRET'),
})
```

#### OKX
```python
exchange = ccxt.okx({
    'options': {'defaultType': 'swap'},
    'apiKey': os.getenv('OKX_API_KEY'),
    'secret': os.getenv('OKX_SECRET'),
    'password': os.getenv('OKX_PASSWORD'),
})
```

**关键方法**:

```python
@retry_on_failure(max_retries=3, delay=5)
def get_ohlcv(self) -> dict
    """
    获取K线数据
    Returns:
        {
            'price': float,          # 当前价格
            'timestamp': str,        # 时间戳
            'high': float,          # 最高价
            'low': float,           # 最低价
            'volume': float,        # 成交量
            'timeframe': str,       # 时间周期
            'price_change': float,  # 价格变化百分比
            'kline_data': list,     # K线数据
            'indicators': dict,     # 技术指标
            'df': DataFrame        # 原始数据
        }
    """

def get_current_position(self) -> dict | None
    """
    获取当前持仓
    Returns:
        {
            'side': str,              # long/short
            'size': float,            # 持仓数量
            'entry_price': float,     # 入场价格
            'unrealized_pnl': float,  # 未实现盈亏
            'symbol': str            # 交易对
        }
        或 None (无持仓)
    """

def set_stop_loss_take_profit(self, position: dict, signal_data: dict) -> None
    """
    设置止损止盈订单
    Args:
        position: 持仓信息
        signal_data: 信号数据（包含止损止盈价格）
    """

def execute_order(self, side: str, amount: float, params: dict = None) -> dict
    """
    执行订单
    Args:
        side: 'buy' 或 'sell'
        amount: 交易数量
        params: 额外参数
    Returns:
        订单信息
    """
```

**订单参数示例**:

```python
# 币安
params = {
    'posSide': 'long',      # 或 'short'
    'reduceOnly': True     # 只减仓
}

# OKX
params = {
    'reduceOnly': True,    # 只减仓
    'tag': 'trading_bot'   # 自定义标签
}
```

---

### 4. AIAnalyzer - AI分析器

**功能**: 使用DeepSeek AI分析市场并生成交易信号

**系统提示词**:
```python
system_prompt = """
你是一位专业的量化交易分析师，专注于{timeframe}周期的技术分析。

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
- 风险收益比至少1:2
"""
```

**分析提示词结构**:
```
1. K线数据
   - 最近5根K线
   - 阳线/阴线
   - 涨跌幅

2. 技术指标
   - RSI (超买/超卖)
   - MACD (趋势)
   - 布林带 (波动率)
   - 均线 (支撑/阻力)

3. 当前行情
   - 价格
   - 成交量
   - 价格变化

4. 持仓信息
   - 当前持仓方向
   - 盈亏情况

5. 分析要求
   - 趋势分析
   - 支撑阻力
   - 风险评估
   - 交易决策
```

**返回格式**:
```json
{
    "signal": "BUY|SELL|HOLD",
    "reason": "具体分析理由",
    "stop_loss": 具体价格,
    "take_profit": 具体价格,
    "confidence": "HIGH|MEDIUM|LOW",
    "risk_reward_ratio": 数值
}
```

**关键方法**:
```python
def analyze_market(self, price_data: dict, current_position: dict = None) -> dict
    """
    分析市场并生成交易信号
    Args:
        price_data: 市场数据
        current_position: 当前持仓（可选）
    Returns:
        交易信号字典
    """
```

---

### 5. TechnicalIndicators - 技术指标计算器

**功能**: 计算常用技术指标

**支持的指标**:

#### RSI (相对强弱指标)
```python
def calculate_rsi(prices: list, period: int = 14) -> float
    """
    计算RSI指标
    Args:
        prices: 价格列表
        period: 周期（默认14）
    Returns:
        RSI值 (0-100)

    解读:
        > 70: 超买区域
        < 30: 超卖区域
        50: 中性
    """
```

#### MACD (指数平滑移动平均线)
```python
def calculate_macd(prices: list) -> tuple
    """
    计算MACD指标
    Args:
        prices: 价格列表
    Returns:
        (macd, signal, histogram)

    解读:
        MACD > Signal: 看涨信号
        MACD < Signal: 看跌信号
        Histogram > 0: 动能增强
    """
```

#### 布林带 (Bollinger Bands)
```python
def calculate_bollinger_bands(prices: list, period: int = 20) -> tuple
    """
    计算布林带
    Args:
        prices: 价格列表
        period: 周期（默认20）
    Returns:
        (upper, middle, lower)

    解读:
        价格触及上轨: 可能回调
        价格触及下轨: 可能反弹
        布林带收窄: 波动率降低，可能突破
        布林带扩张: 波动率增加
    """
```

#### 移动平均线 (SMA)
```python
def calculate_sma(prices: list, period: int) -> float
    """
    计算简单移动平均线
    Args:
        prices: 价格列表
        period: 周期
    Returns:
        SMA值
    """
```

---

### 6. RiskManager - 风险管理器

**功能**: 综合风险管理，包括回撤保护、冷静期、每日限制

#### DrawdownProtection - 最大回撤保护
```python
class DrawdownProtection:
    def __init__(self, max_drawdown: float = 0.2):
        """
        初始化回撤保护
        Args:
            max_drawdown: 最大回撤比例（0.2 = 20%）
        """
        self.initial_balance = None
        self.peak_balance = None
        self.max_drawdown = max_drawdown

    def check_drawdown(self, current_balance: float) -> bool:
        """
        检查是否触发回撤保护
        Args:
            current_balance: 当前余额
        Returns:
            True: 触发保护，应停止交易
            False: 正常
        """
```

**计算公式**:
```python
drawdown = (peak_balance - current_balance) / peak_balance

if drawdown >= max_drawdown:
    # 触发保护，停止交易
```

#### CooldownManager - 冷静期管理
```python
class CooldownManager:
    def __init__(self):
        """初始化冷静期管理器"""
        self.consecutive_losses = 0
        self.last_trade_time = None
        self.max_losses = CONFIG['risk_management']['max_consecutive_losses']  # 3
        self.cooldown_period = CONFIG['risk_management']['cooldown_period']     # 3600秒

    def record_trade(self, pnl: float) -> None:
        """
        记录交易结果
        Args:
            pnl: 盈亏金额
        """

    def can_trade(self) -> bool:
        """
        检查是否可以交易
        Returns:
            True: 可以交易
            False: 冷静期中
        """
```

**逻辑**:
```python
if consecutive_losses >= 3:
    if time_since_last_trade < 3600:  # 1小时
        return False  # 冷静期中
    else:
        consecutive_losses = 0  # 重置
        return True
```

#### RiskManager - 综合风险管理
```python
class RiskManager:
    def check_daily_limits(self) -> bool:
        """
        检查每日限制
        Returns:
            True: 通过检查
            False: 超出限制
        """
        # 1. 检查交易次数
        if today_trades >= max_daily_trades:
            return False

        # 2. 检查每日亏损
        if daily_loss >= max_daily_loss:
            return False

        return True

    def calculate_position_size(
        self,
        balance: float,
        entry_price: float,
        stop_loss_price: float
    ) -> float:
        """
        根据风险计算仓位大小
        Args:
            balance: 账户余额
            entry_price: 入场价格
            stop_loss_price: 止损价格
        Returns:
            建议的仓位大小
        """
```

**仓位计算公式**:
```python
risk_amount = balance * risk_per_trade  # 2%
price_diff = abs(entry_price - stop_loss_price)
position_size = risk_amount / price_diff
```

---

### 7. TelegramNotifier - Telegram通知器

**功能**: 发送Telegram通知

**通知类型**:

#### 1. 交易信号通知
```python
def notify_trade(self, signal_data: dict, price_data: dict):
    """
    发送交易信号通知
    """
    message = f"""
🤖 *交易信号*

📊 币种: {symbol}
💰 价格: ${price:,.2f}
📈 信号: {signal}
💪 信心: {confidence}
📝 理由: {reason}
🛡️ 止损: ${stop_loss:,.2f}
🎯 止盈: ${take_profit:,.2f}
    """
```

#### 2. 错误通知
```python
def notify_error(self, error_msg: str):
    """
    发送错误通知
    """
    message = f"❌ *交易错误*\n\n{error_msg}"
```

#### 3. 每日总结
```python
def notify_daily_summary(self, stats: dict):
    """
    发送每日总结
    """
    message = f"""
📊 *每日交易总结*

总交易: {total_trades}
盈利: {winning_trades}
亏损: {losing_trades}
胜率: {win_rate:.2f}%
总盈亏: {total_pnl:.2f} USDT
当前余额: {balance:.2f} USDT
    """
```

---

### 8. Backtester - 回测引擎

**功能**: 在历史数据上测试策略

**回测流程**:
```
1. 获取历史数据 (fetch_historical_data)
   ↓
2. 遍历每根K线
   ↓
3. 计算技术指标
   ↓
4. 获取交易信号 (AI或简单策略)
   ↓
5. 模拟执行交易
   ↓
6. 检查止损止盈
   ↓
7. 记录权益变化
   ↓
8. 计算性能指标
```

**性能指标**:

```python
results = {
    'initial_balance': 1000,
    'final_balance': 1250,
    'total_pnl': 250,
    'total_return': 25.0,  # %
    'total_trades': 50,
    'winning_trades': 30,
    'losing_trades': 20,
    'win_rate': 60.0,      # %
    'avg_win': 15.0,
    'avg_loss': -7.5,
    'max_drawdown': 8.5,   # %
    'sharpe_ratio': 1.5,
    'profit_factor': 2.0   # 盈利总额/亏损总额
}
```

**关键方法**:
```python
def run_backtest(self, df: DataFrame, strategy: str = 'ai') -> dict:
    """
    运行回测
    Args:
        df: 历史K线数据
        strategy: 'ai' 或 'simple_ma'
    Returns:
        回测结果字典
    """

def plot_equity_curve(self, save_path: str = 'equity_curve.png'):
    """
    绘制权益曲线
    Args:
        save_path: 保存路径
    """

def save_trades_to_csv(self, filename: str = 'backtest_trades.csv'):
    """
    保存交易记录到CSV
    Args:
        filename: 文件名
    """
```

---

## API文档

### 环境变量

**.env 文件**:
```bash
# DeepSeek API
DEEPSEEK_API_KEY=your_key_here

# 币安 API
BINANCE_API_KEY=your_key_here
BINANCE_SECRET=your_secret_here

# OKX API
OKX_API_KEY=your_key_here
OKX_SECRET=your_secret_here
OKX_PASSWORD=your_password_here

# Telegram (可选)
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

### 配置参数

**config.yaml 完整参数**:

```yaml
trading:
  exchange: binance              # 交易所: binance 或 okx
  symbol: "BTC/USDT"            # 交易对
  amount: 0.001                 # 每次交易数量
  leverage: 10                  # 杠杆倍数 (1-125)
  timeframe: "15m"              # K线周期: 1m, 5m, 15m, 30m, 1h, 4h, 1d
  test_mode: true               # 测试模式: true=模拟, false=真实

risk_management:
  max_position_value: 1000      # 最大持仓价值 (USDT)
  max_daily_trades: 20          # 每日最大交易次数
  max_daily_loss: 100           # 每日最大亏损 (USDT)
  max_drawdown: 0.2             # 最大回撤比例 (0.2 = 20%)
  risk_per_trade: 0.02          # 每次交易风险比例 (0.02 = 2%)
  max_consecutive_losses: 3     # 最大连续亏损次数
  cooldown_period: 3600         # 冷静期时长 (秒)

notifications:
  enable_telegram: false        # 启用Telegram通知
  telegram_bot_token: ""        # Bot Token
  telegram_chat_id: ""          # Chat ID

logging:
  level: "INFO"                 # 日志级别: DEBUG, INFO, WARNING, ERROR
  max_file_size: 10485760       # 日志文件最大大小 (字节)
  backup_count: 5               # 保留的日志文件数量
```

---

## 开发指南

### 开发环境设置

#### 1. 克隆项目
```bash
git clone <repository_url>
cd ds_trade
```

#### 2. 创建虚拟环境
```bash
conda create -n ds_trade_dev python=3.10
conda activate ds_trade_dev
```

#### 3. 安装依赖
```bash
pip install -r requirements.txt

# 安装开发依赖（可选）
pip install pytest black flake8 mypy
```

#### 4. 配置
```bash
cp .env.example .env
# 编辑.env，填入测试用的API密钥

cp config.yaml config_dev.yaml
# 编辑config_dev.yaml，设置test_mode: true
```

### 代码规范

#### Python代码风格
遵循 PEP 8 规范

```bash
# 格式化代码
black trading_bot_improved.py

# 检查代码风格
flake8 trading_bot_improved.py

# 类型检查
mypy trading_bot_improved.py
```

#### 命名规范
```python
# 类名：大驼峰
class TradingBot:
    pass

# 函数名：小写+下划线
def get_current_position():
    pass

# 常量：大写+下划线
MAX_RETRIES = 3

# 私有方法：下划线前缀
def _internal_method():
    pass
```

#### 文档字符串
```python
def calculate_rsi(prices: list, period: int = 14) -> float:
    """
    计算RSI指标

    Args:
        prices: 价格列表
        period: 计算周期，默认14

    Returns:
        float: RSI值 (0-100)

    Raises:
        ValueError: 如果prices长度不足

    Example:
        >>> prices = [100, 102, 101, 103, 105]
        >>> rsi = calculate_rsi(prices, period=5)
        >>> print(rsi)
        65.5
    """
    pass
```

### 添加新功能

#### 1. 添加新的技术指标

**步骤**:
1. 在 `TechnicalIndicators` 类中添加新方法
2. 在 `calculate_all_indicators()` 中调用
3. 更新AI提示词，让AI考虑新指标

**示例**:
```python
class TechnicalIndicators:
    @staticmethod
    def calculate_stochastic(df: pd.DataFrame, period: int = 14) -> tuple:
        """
        计算随机指标 (KDJ)

        Args:
            df: 包含high, low, close的DataFrame
            period: 周期

        Returns:
            (k, d): K值和D值
        """
        low_min = df['low'].rolling(window=period).min()
        high_max = df['high'].rolling(window=period).max()

        k = 100 * (df['close'] - low_min) / (high_max - low_min)
        d = k.rolling(window=3).mean()

        return k.iloc[-1], d.iloc[-1]

    @staticmethod
    def calculate_all_indicators(df: pd.DataFrame) -> dict:
        """计算所有技术指标"""
        indicators = {
            # 现有指标
            'rsi': TechnicalIndicators.calculate_rsi(closes),
            # ... 其他指标

            # 新指标
            'stoch_k': None,
            'stoch_d': None,
        }

        # 计算新指标
        if len(df) >= 14:
            k, d = TechnicalIndicators.calculate_stochastic(df)
            indicators['stoch_k'] = k
            indicators['stoch_d'] = d

        return indicators
```

#### 2. 添加新的交易所

**步骤**:
1. 在 `ExchangeManager.__init__()` 添加新交易所配置
2. 测试API连接
3. 适配订单参数格式

**示例**:
```python
class ExchangeManager:
    def initialize_exchange(self):
        """初始化交易所"""
        exchange_type = CONFIG['trading']['exchange']

        if exchange_type == 'binance':
            # 现有代码
            pass
        elif exchange_type == 'okx':
            # 现有代码
            pass
        elif exchange_type == 'bybit':
            # 新交易所
            exchange = ccxt.bybit({
                'apiKey': os.getenv('BYBIT_API_KEY'),
                'secret': os.getenv('BYBIT_SECRET'),
                'options': {'defaultType': 'linear'}
            })
        else:
            raise ValueError(f"不支持的交易所: {exchange_type}")

        return exchange
```

#### 3. 添加新的策略

**步骤**:
1. 创建新的策略类
2. 实现 `analyze()` 方法
3. 在回测器中添加策略选项

**示例**:
```python
class Strategy:
    """策略基类"""
    def analyze(self, price_data: dict) -> dict:
        raise NotImplementedError

class MACDStrategy(Strategy):
    """MACD策略"""
    def analyze(self, price_data: dict) -> dict:
        indicators = price_data['indicators']
        macd = indicators.get('macd')
        signal = indicators.get('macd_signal')

        if macd is None or signal is None:
            return {'signal': 'HOLD', 'reason': '数据不足'}

        # MACD金叉
        if macd > signal and macd > 0:
            return {
                'signal': 'BUY',
                'reason': 'MACD金叉，趋势向上',
                'confidence': 'MEDIUM',
                'stop_loss': price_data['price'] * 0.97,
                'take_profit': price_data['price'] * 1.06
            }
        # MACD死叉
        elif macd < signal and macd < 0:
            return {
                'signal': 'SELL',
                'reason': 'MACD死叉，趋势向下',
                'confidence': 'MEDIUM',
                'stop_loss': price_data['price'] * 1.03,
                'take_profit': price_data['price'] * 0.94
            }
        else:
            return {'signal': 'HOLD', 'reason': '无明确信号'}
```

---

## 测试指南

### 单元测试

#### 创建测试文件
```bash
mkdir -p tests
touch tests/__init__.py
touch tests/test_risk_manager.py
```

#### 测试示例

**tests/test_risk_manager.py**:
```python
import pytest
from trading_bot_improved import DrawdownProtection, CooldownManager

class TestDrawdownProtection:
    def test_initial_balance(self):
        """测试初始余额设置"""
        dp = DrawdownProtection(max_drawdown=0.2)
        assert dp.initial_balance is None

        # 第一次检查，设置初始余额
        dp.check_drawdown(1000)
        assert dp.initial_balance == 1000
        assert dp.peak_balance == 1000

    def test_drawdown_trigger(self):
        """测试回撤触发"""
        dp = DrawdownProtection(max_drawdown=0.2)
        dp.check_drawdown(1000)  # 初始余额

        # 余额下降到800，回撤20%，应该触发
        result = dp.check_drawdown(800)
        assert result == True

    def test_drawdown_no_trigger(self):
        """测试回撤不触发"""
        dp = DrawdownProtection(max_drawdown=0.2)
        dp.check_drawdown(1000)

        # 余额下降到850，回撤15%，不应触发
        result = dp.check_drawdown(850)
        assert result == False

class TestCooldownManager:
    def test_consecutive_losses(self):
        """测试连续亏损"""
        cm = CooldownManager()

        # 记录3次亏损
        cm.record_trade(-10)
        cm.record_trade(-10)
        cm.record_trade(-10)

        assert cm.consecutive_losses == 3
        assert cm.can_trade() == False  # 应该进入冷静期

    def test_reset_after_win(self):
        """测试盈利后重置"""
        cm = CooldownManager()

        cm.record_trade(-10)
        cm.record_trade(-10)
        assert cm.consecutive_losses == 2

        # 盈利后重置
        cm.record_trade(20)
        assert cm.consecutive_losses == 0
```

#### 运行测试
```bash
# 运行所有测试
pytest tests/

# 运行特定测试文件
pytest tests/test_risk_manager.py

# 显示详细输出
pytest -v tests/

# 显示覆盖率
pytest --cov=trading_bot_improved tests/
```

### 集成测试

**tests/test_integration.py**:
```python
import pytest
from trading_bot_improved import TradingBot, CONFIG

class TestIntegration:
    @pytest.fixture
    def bot(self):
        """创建测试机器人"""
        # 确保测试模式
        CONFIG['trading']['test_mode'] = True
        bot = TradingBot()
        return bot

    def test_full_trading_cycle(self, bot):
        """测试完整交易周期"""
        # 执行一次交易循环
        bot.run()

        # 检查是否记录了交易
        trades = bot.db.get_today_trades()
        assert len(trades) > 0

    def test_risk_limits(self, bot):
        """测试风险限制"""
        # 模拟多次交易，检查是否触发限制
        # ...
```

---

## 部署指南

### 生产环境部署

#### 1. 服务器准备
```bash
# 更新系统
apt-get update && apt-get upgrade -y

# 安装必要工具
apt-get install -y git python3-pip npm

# 安装PM2
npm install -g pm2
```

#### 2. 部署代码
```bash
# 克隆代码
git clone <repository_url> /opt/ds_trade
cd /opt/ds_trade

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 3. 配置
```bash
# 复制配置文件
cp .env.example .env
cp config.yaml config_prod.yaml

# 编辑配置
nano .env
nano config_prod.yaml

# 设置权限
chmod 600 .env
```

#### 4. 使用PM2启动
```bash
# 启动机器人
pm2 start trading_bot_improved.py \
    --name crypto_bot \
    --interpreter python \
    --watch \
    --max-memory-restart 500M

# 保存PM2配置
pm2 save

# 设置开机自启
pm2 startup
```

#### 5. 监控
```bash
# 查看日志
pm2 logs crypto_bot

# 查看状态
pm2 status

# 查看详细信息
pm2 show crypto_bot

# 重启
pm2 restart crypto_bot

# 停止
pm2 stop crypto_bot
```

### Docker部署

**Dockerfile**:
```dockerfile
FROM python:3.10-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY . .

# 创建必要目录
RUN mkdir -p logs data

# 运行
CMD ["python", "trading_bot_improved.py"]
```

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  trading_bot:
    build: .
    container_name: crypto_trading_bot
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./data:/app/data
      - ./config.yaml:/app/config.yaml
    environment:
      - TZ=Asia/Shanghai
```

**部署命令**:
```bash
# 构建镜像
docker-compose build

# 启动容器
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止
docker-compose down
```

---

## 贡献指南

### 贡献流程

1. **Fork项目**
2. **创建特性分支**
   ```bash
   git checkout -b feature/new-indicator
   ```

3. **编写代码**
   - 遵循代码规范
   - 添加测试
   - 更新文档

4. **提交代码**
   ```bash
   git add .
   git commit -m "feat: 添加KDJ指标"
   ```

5. **推送到Fork仓库**
   ```bash
   git push origin feature/new-indicator
   ```

6. **创建Pull Request**

### 提交信息规范

使用 Conventional Commits 规范:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**类型 (type)**:
- `feat`: 新功能
- `fix`: 修复bug
- `docs`: 文档更新
- `style`: 代码格式
- `refactor`: 重构
- `test`: 测试
- `chore`: 构建/工具

**示例**:
```
feat(indicators): 添加KDJ指标计算

- 实现KDJ指标计算逻辑
- 添加单元测试
- 更新AI提示词

Closes #123
```

### 代码审查清单

- [ ] 代码遵循PEP 8规范
- [ ] 添加了必要的文档字符串
- [ ] 添加了单元测试
- [ ] 测试通过
- [ ] 更新了相关文档
- [ ] 没有引入新的依赖（或已说明）
- [ ] 向后兼容

---

## 常见开发问题

### 1. 如何调试AI分析结果？

**方法**:
```python
# 在AIAnalyzer.analyze_market()中添加调试输出
logger.debug(f"提示词: {prompt}")
logger.debug(f"AI响应: {result}")
```

### 2. 如何测试新的交易所？

**步骤**:
1. 使用测试网API密钥
2. 设置 `test_mode: true`
3. 小额测试
4. 验证订单格式

### 3. 如何优化回测速度？

**优化方法**:
- 减少历史数据量
- 使用缓存避免重复计算
- 简化策略逻辑
- 使用多进程并行处理

### 4. 如何添加新的风险控制规则？

**示例**:
```python
class RiskManager:
    def check_volatility_limit(self, price_data: dict) -> bool:
        """检查波动率限制"""
        volatility = price_data.get('volatility', 0)

        if volatility > 0.05:  # 5%
            logger.warning("市场波动过大，暂停交易")
            return False

        return True
```

---

## 版本历史

### v2.0.0 (2025-11-19) - 改进版
- ✅ 完整的风险管理系统
- ✅ 自动止损止盈
- ✅ 数据库记录
- ✅ Telegram通知
- ✅ 回测功能
- ✅ 多币种支持

### v1.0.0 (2024) - 原始版
- ✅ 基础交易功能
- ✅ DeepSeek AI分析
- ⚠️ 无风险管理

---

## 许可证

MIT License

---

## 联系方式

- 文档问题: 查看 USER_GUIDE.md
- Bug报告: GitHub Issues
- 功能建议: IMPROVEMENT_SUGGESTIONS.md

---

最后更新: 2025-11-19
版本: 2.0.0
