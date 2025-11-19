# 📘 加密货币自动交易机器人 - 使用指南

## 目录
1. [快速开始](#快速开始)
2. [配置说明](#配置说明)
3. [使用方法](#使用方法)
4. [功能介绍](#功能介绍)
5. [常见问题](#常见问题)
6. [安全建议](#安全建议)

---

## 快速开始

### 1. 环境准备

#### 系统要求
- Ubuntu 18.04+ 或其他Linux发行版
- Python 3.10+
- 稳定的网络连接

#### 安装Anaconda（推荐）
```bash
# 下载Anaconda
wget https://repo.anaconda.com/archive/Anaconda3-2024.10-1-Linux-x86_64.sh

# 安装
bash Anaconda3-2024.10-1-Linux-x86_64.sh

# 配置环境
source /root/anaconda3/etc/profile.d/conda.sh
echo ". /root/anaconda3/etc/profile.d/conda.sh" >> ~/.bashrc
```

### 2. 创建虚拟环境

```bash
# 创建Python 3.10环境
conda create -n ds_trade python=3.10

# 激活环境
conda activate ds_trade
```

### 3. 安装依赖

```bash
# 进入项目目录
cd ds_trade

# 安装依赖
pip install -r requirements.txt
```

### 4. 配置API密钥

```bash
# 复制环境变量示例文件
cp .env.example .env

# 编辑.env文件，填入你的API密钥
nano .env
```

**必填项**：
- `DEEPSEEK_API_KEY`: DeepSeek AI的API密钥
- `BINANCE_API_KEY` 和 `BINANCE_SECRET`: 币安API（如果使用币安）
- `OKX_API_KEY`, `OKX_SECRET`, `OKX_PASSWORD`: OKX API（如果使用OKX）

### 5. 修改配置文件

编辑 `config.yaml`：

```bash
nano config.yaml
```

**关键配置**：
```yaml
trading:
  exchange: binance  # 或 okx
  symbol: "BTC/USDT"
  amount: 0.001      # 每次交易数量
  leverage: 10       # 杠杆倍数
  timeframe: "15m"   # K线周期
  test_mode: true    # ⚠️ 改为false才会真实交易
```

---

## 配置说明

### config.yaml 配置详解

#### 交易配置 (trading)
```yaml
trading:
  # 交易所选择
  exchange: binance        # binance 或 okx

  # 交易对
  symbol: "BTC/USDT"       # 交易的币种对

  # 交易数量
  amount: 0.001            # 每次交易的BTC数量

  # 杠杆倍数
  leverage: 10             # 1-125x（根据交易所规则）

  # K线周期
  timeframe: "15m"         # 1m, 5m, 15m, 30m, 1h, 4h, 1d

  # 测试模式
  test_mode: true          # true=模拟, false=真实交易
```

#### 风险管理 (risk_management)
```yaml
risk_management:
  # 最大持仓价值（USDT）
  max_position_value: 1000

  # 每日最大交易次数
  max_daily_trades: 20

  # 每日最大亏损（USDT）
  max_daily_loss: 100

  # 最大回撤比例（0.2 = 20%）
  max_drawdown: 0.2

  # 每次交易风险比例（0.02 = 2%）
  risk_per_trade: 0.02

  # 最大连续亏损次数（触发冷静期）
  max_consecutive_losses: 3

  # 冷静期时长（秒）
  cooldown_period: 3600
```

#### 通知配置 (notifications)
```yaml
notifications:
  # 启用Telegram通知
  enable_telegram: false

  # Telegram配置
  telegram_bot_token: "your_bot_token"
  telegram_chat_id: "your_chat_id"
```

**获取Telegram配置**：
1. 找 @BotFather 创建机器人，获取 `bot_token`
2. 找 @userinfobot 获取你的 `chat_id`

---

## 使用方法

### 版本选择

项目提供了三个版本：

#### 1. 原始版本（不推荐）
- `deepseek.py` - 币安版本
- `deepseek_ok版本.py` - OKX版本

**特点**：
- 基础功能
- 缺少风险管理
- 没有止损止盈
- 不推荐使用

#### 2. 改进版（推荐）⭐
- `trading_bot_improved.py`

**特点**：
- ✅ 完整的风险管理
- ✅ 自动止损止盈
- ✅ 完善的日志系统
- ✅ 数据库记录
- ✅ Telegram通知
- ✅ 异常处理和重试
- ✅ 技术指标（RSI, MACD, 布林带）
- ✅ 性能统计

**运行**：
```bash
python trading_bot_improved.py
```

#### 3. 多币种版
- `multi_symbol_bot.py`

**特点**：
- 支持同时交易多个币种
- 并行处理
- 独立的风险管理

**运行**：
```bash
python multi_symbol_bot.py
```

### 回测工具

在实盘前测试策略：

```bash
python backtester.py
```

**功能**：
- 历史数据回测
- 策略性能评估
- 权益曲线图
- 交易记录导出

---

## 功能介绍

### 1. 风险管理系统

#### 自动止损止盈
- AI给出止损止盈价格后，自动设置订单
- 达到价格自动平仓
- 保护本金，锁定利润

#### 最大回撤保护
- 监控账户最大回撤
- 超过设定比例（默认20%）自动停止交易
- 防止极端行情导致巨额亏损

#### 交易冷静期
- 连续亏损3次后强制休息1小时
- 避免情绪化交易
- 防止连续亏损

#### 每日限制
- 限制每日最大交易次数
- 限制每日最大亏损金额
- 达到限制自动停止

### 2. AI分析系统

#### 技术指标
- **RSI**：相对强弱指标，判断超买超卖
- **MACD**：趋势跟踪指标
- **布林带**：波动率指标
- **均线**：趋势判断

#### AI决策
- 分析K线形态
- 综合技术指标
- 评估市场风险
- 给出交易信号（BUY/SELL/HOLD）
- 提供止损止盈建议

### 3. 数据管理

#### 交易记录
- SQLite数据库存储
- 完整的交易历史
- 盈亏统计
- 可导出分析

#### 日志系统
- 自动轮换日志文件
- 详细的操作记录
- 错误追踪
- 调试信息

### 4. 通知系统

#### Telegram通知
- 交易信号通知
- 订单执行通知
- 错误告警
- 每日总结

---

## 常见问题

### Q1: 如何获取API密钥？

**DeepSeek**：
1. 访问 https://platform.deepseek.com/
2. 注册账号
3. 创建API Key

**币安**：
1. 访问 https://www.binance.com/
2. 账户设置 → API管理
3. 创建API Key
4. ⚠️ 记得启用"期货交易"权限

**OKX**：
1. 访问 https://www.okx.com/
2. 个人中心 → API
3. 创建API Key
4. 设置交易密码（Passphrase）

### Q2: test_mode是什么？

- `test_mode: true`：模拟模式，不会真实下单，用于测试
- `test_mode: false`：实盘模式，会真实下单，会有资金风险

⚠️ **务必先在测试模式下运行稳定后再切换到实盘！**

### Q3: 如何选择合适的参数？

**保守策略**：
```yaml
amount: 0.001        # 小额
leverage: 5          # 低杠杆
risk_per_trade: 0.01 # 1%风险
max_daily_loss: 50   # 小亏损限制
```

**激进策略**（不推荐）：
```yaml
amount: 0.01
leverage: 20
risk_per_trade: 0.05
max_daily_loss: 200
```

### Q4: 如何运行在后台？

使用 PM2：

```bash
# 安装PM2
npm install pm2 -g

# 启动机器人
pm2 start trading_bot_improved.py --name "crypto_bot" --interpreter python

# 查看日志
pm2 logs crypto_bot

# 停止
pm2 stop crypto_bot

# 重启
pm2 restart crypto_bot
```

### Q5: 为什么没有收到Telegram通知？

检查：
1. `config.yaml` 中 `enable_telegram: true`
2. `bot_token` 和 `chat_id` 填写正确
3. 网络能访问 Telegram API

测试：
```python
from trading_bot_improved import TelegramNotifier, CONFIG
notifier = TelegramNotifier()
notifier.send_message("测试消息")
```

### Q6: 如何查看交易记录？

```bash
# 查看数据库
sqlite3 data/trades.db

# SQL查询
SELECT * FROM trades ORDER BY id DESC LIMIT 10;

# 导出CSV
python -c "
from trading_bot_improved import TradeDatabase
import pandas as pd
db = TradeDatabase()
cursor = db.conn.execute('SELECT * FROM trades')
df = pd.DataFrame(cursor.fetchall())
df.to_csv('trades_export.csv', index=False)
"
```

### Q7: 机器人崩溃了怎么办？

1. 查看日志：`logs/trading_bot.log`
2. 检查错误信息
3. 常见问题：
   - API密钥错误 → 检查`.env`
   - 网络连接问题 → 检查网络
   - 余额不足 → 充值
   - API权限不足 → 检查API设置

---

## 安全建议

### ⚠️ 风险警告

1. **加密货币交易有极高风险**
   - 可能损失全部本金
   - 杠杆交易风险更大
   - AI分析不保证盈利

2. **建议措施**
   - 只投入能承受损失的资金
   - 从小额开始测试
   - 先在测试模式运行至少1周
   - 持续监控机器人状态
   - 设置合理的风险限制

### 🔒 安全措施

1. **保护API密钥**
   ```bash
   # 设置文件权限
   chmod 600 .env

   # 不要提交到Git
   echo ".env" >> .gitignore
   ```

2. **API权限设置**
   - 只启用必要权限（交易）
   - 不要启用提现权限
   - 设置IP白名单

3. **资金管理**
   - 使用子账户
   - 只存放交易所需资金
   - 定期提取利润

4. **监控告警**
   - 启用Telegram通知
   - 设置合理的风险限制
   - 定期查看日志和交易记录

### 📝 最佳实践

1. **测试流程**
   ```
   测试模式1周 → 小额实盘1周 → 逐步增加资金
   ```

2. **定期检查**
   - 每天查看交易记录
   - 每周分析策略表现
   - 根据表现调整参数

3. **策略优化**
   - 使用回测工具验证
   - A/B测试不同参数
   - 记录优化过程

4. **应急预案**
   - 极端行情时手动干预
   - 准备好紧急止损方案
   - 保持冷静，不要恐慌

---

## 技术支持

### 日志位置
- 交易日志：`logs/trading_bot.log`
- 数据库：`data/trades.db`
- 配置文件：`config.yaml`

### 项目结构
```
ds_trade/
├── trading_bot_improved.py   # 主程序（改进版）
├── multi_symbol_bot.py        # 多币种版本
├── backtester.py              # 回测工具
├── config.yaml                # 配置文件
├── .env                       # API密钥（需自己创建）
├── requirements.txt           # 依赖列表
├── logs/                      # 日志目录
├── data/                      # 数据库目录
└── USER_GUIDE.md             # 本文档
```

### 升级说明

查看 `IMPROVEMENT_SUGGESTIONS.md` 了解所有改进内容。

---

## 免责声明

本软件仅供学习和研究使用。使用本软件进行交易的所有风险由用户自行承担。作者不对任何直接或间接的损失负责。

**请在充分理解风险的情况下谨慎使用！**

---

最后更新：2025-11-19
