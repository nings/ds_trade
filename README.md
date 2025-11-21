# BTC/USDT 自动交易机器人

基于 DeepSeek AI 的加密货币自动交易系统，支持 Binance 和 OKX 交易所。

## 风险警告

**个人喜欢玩黑箱文化，你们不一样，别上头。**

加密货币交易具有高风险，请谨慎使用本系统，仅用于学习和测试。

## 项目特点

- 模块化架构设计，代码清晰易维护
- 支持 Binance 和 OKX 两大交易所
- 基于 DeepSeek AI 进行智能市场分析
- 支持多种K线周期（1小时、15分钟等）
- 完整的日志系统
- 测试模式和实盘模式切换

## 项目结构

```
ds_trade/
├── config/              # 配置管理模块
│   ├── __init__.py
│   ├── settings.py      # 交易配置
│   └── constants.py     # 常量定义
├── exchanges/           # 交易所模块
│   ├── __init__.py
│   ├── base.py         # 交易所基类
│   ├── binance.py      # Binance实现
│   ├── okx.py          # OKX实现
│   └── factory.py      # 交易所工厂
├── analyzers/           # 分析器模块
│   ├── __init__.py
│   ├── deepseek.py     # DeepSeek AI分析器
│   └── technical.py    # 技术指标分析
├── trading/             # 交易执行模块
│   ├── __init__.py
│   ├── bot.py          # 交易机器人主逻辑
│   ├── executor.py     # 交易执行器
│   └── position.py     # 仓位管理
├── data/                # 数据处理模块
│   ├── __init__.py
│   └── market.py       # 市场数据处理
├── utils/               # 工具模块
│   ├── __init__.py
│   ├── logger.py       # 日志工具
│   └── helpers.py      # 辅助函数
├── main_binance.py      # Binance启动文件
├── main_okx.py          # OKX启动文件
├── .env.example         # 环境变量示例
├── .gitignore
├── requirements.txt
└── README.md
```

## 环境准备

### 1. 准备服务器

推荐使用 Ubuntu 服务器（阿里云香港或新加坡轻量云服务器）

### 2. 安装 Anaconda

```bash
wget https://repo.anaconda.com/archive/Anaconda3-2024.10-1-Linux-x86_64.sh
bash Anaconda3-2024.10-1-Linux-x86_64.sh
source /root/anaconda3/etc/profile.d/conda.sh
echo ". /root/anaconda3/etc/profile.d/conda.sh" >> ~/.bashrc
```

### 3. 创建Python环境

```bash
conda create -n ds python=3.10
conda activate ds
```

### 4. 更新系统

```bash
apt-get update
apt-get upgrade
```

### 5. 安装 PM2（可选，用于进程管理）

```bash
apt install npm
npm install pm2 -g
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填写API密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# DeepSeek API密钥
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# Binance API密钥（使用Binance时需要）
BINANCE_API_KEY=your_binance_api_key_here
BINANCE_SECRET=your_binance_secret_here

# OKX API密钥（使用OKX时需要）
OKX_API_KEY=your_okx_api_key_here
OKX_SECRET=your_okx_secret_here
OKX_PASSWORD=your_okx_password_here

# 测试模式（True=模拟交易，False=真实交易）
TEST_MODE=True
```

### 3. 运行机器人

**使用 Binance：**
```bash
python main_binance.py
```

**使用 OKX：**
```bash
python main_okx.py
```

### 4. 使用 PM2 后台运行（推荐）

**Binance：**
```bash
pm2 start main_binance.py --name btc-bot-binance --interpreter python
```

**OKX：**
```bash
pm2 start main_okx.py --name btc-bot-okx --interpreter python
```

**查看日志：**
```bash
pm2 logs btc-bot-binance
# 或
pm2 logs btc-bot-okx
```

**管理进程：**
```bash
pm2 list          # 查看所有进程
pm2 stop <name>   # 停止进程
pm2 restart <name> # 重启进程
pm2 delete <name>  # 删除进程
```

## 配置说明

### 交易参数配置

在 `config/settings.py` 中可以自定义交易参数：

- `symbol`: 交易对（默认 BTC/USDT）
- `amount`: 每次交易数量
- `leverage`: 杠杆倍数（默认 10x）
- `timeframe`: K线周期（'1h'、'15m' 等）
- `test_mode`: 测试模式开关

### 持仓模式

**单向持仓模式** - 同一时间只持有多仓或空仓之一

## 功能特性

### 1. 智能市场分析
- 使用 DeepSeek AI 分析K线数据
- 结合技术指标（SMA、趋势等）
- 生成 BUY/SELL/HOLD 交易信号

### 2. 自动交易执行
- 自动开仓、平仓
- 支持止损止盈建议
- 完整的仓位管理

### 3. 风险控制
- 测试模式支持
- 详细的交易日志
- 实时持仓监控

### 4. 多交易所支持
- Binance 永续合约
- OKX 永续合约
- 统一的接口设计

## 视频教程

https://www.youtube.com/watch?v=Yv-AMVaWUVg

## 注意事项

1. **首次使用请开启测试模式** (`TEST_MODE=True`)
2. **妥善保管API密钥**，不要泄露给他人
3. **设置合理的交易数量**，避免过度杠杆
4. **定期检查日志**，监控机器人运行状态
5. **市场有风险，投资需谨慎**

## 常见问题

### Q: 如何切换到实盘交易？
A: 在 `.env` 文件中设置 `TEST_MODE=False`

### Q: 如何修改交易周期？
A: 修改 `config/settings.py` 中的 `timeframe` 参数

### Q: 支持哪些交易对？
A: 目前主要支持 BTC/USDT，可以修改 `symbol` 参数支持其他交易对

### Q: 如何查看交易日志？
A: 程序会输出到控制台，使用 PM2 时可通过 `pm2 logs` 查看

## 免责声明

本项目仅供学习和研究使用。使用本系统进行实盘交易产生的任何损失，开发者概不负责。请务必充分理解加密货币交易的风险，并在充分测试后谨慎使用。

## 开源协议

MIT License
