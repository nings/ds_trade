# 🤖 DS Trade - AI驱动的加密货币自动交易机器人

基于DeepSeek AI的加密货币自动交易系统，支持币安(Binance)和OKX交易所。

## ⚠️ 风险警告

**加密货币交易有极高风险，可能损失全部本金。本软件仅供学习研究，使用者需自行承担所有风险。**

- 杠杆交易风险极大
- AI分析不保证盈利
- 务必先用测试模式运行
- 只投入能承受损失的资金

---

## ✨ 功能特性

### 改进版功能（推荐使用）

✅ **完整的风险管理系统**
- 自动止损止盈订单
- 最大回撤保护（默认20%）
- 每日交易次数和亏损限制
- 连续亏损后强制冷静期

✅ **AI智能分析**
- DeepSeek深度市场分析
- 多种技术指标（RSI、MACD、布林带）
- 基于风险收益比的交易决策
- 专业化的交易信号生成

✅ **数据管理**
- SQLite数据库记录所有交易
- 自动轮换日志系统
- 完整的交易历史追踪
- 性能统计面板

✅ **通知与监控**
- Telegram实时通知
- 错误告警
- 交易执行通知
- 每日总结报告

✅ **高级功能**
- 多币种并行交易
- 策略回测工具
- 异常处理和自动重试
- 配置文件化管理

---

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装Anaconda
wget https://repo.anaconda.com/archive/Anaconda3-2024.10-1-Linux-x86_64.sh
bash Anaconda3-2024.10-1-Linux-x86_64.sh

# 配置环境
source /root/anaconda3/etc/profile.d/conda.sh
echo ". /root/anaconda3/etc/profile.d/conda.sh" >> ~/.bashrc

# 创建虚拟环境
conda create -n ds_trade python=3.10
conda activate ds_trade
```

### 2. 安装依赖

```bash
pip install -r requirements.txt

# 如果使用PM2管理进程
apt-get update
apt-get upgrade
apt install npm
npm install pm2 -g
```

### 3. 配置

```bash
# 1. 复制环境变量示例
cp .env.example .env

# 2. 编辑.env，填入API密钥
nano .env

# 3. 修改config.yaml配置交易参数
nano config.yaml
```

**必需的API密钥**：
- `DEEPSEEK_API_KEY`: 从 https://platform.deepseek.com/ 获取
- `BINANCE_API_KEY` 和 `BINANCE_SECRET`: 币安API（如果使用币安）
- `OKX_API_KEY`, `OKX_SECRET`, `OKX_PASSWORD`: OKX API（如果使用OKX）

### 4. 运行

```bash
# 推荐：使用改进版（包含所有安全功能）
python trading_bot_improved.py

# 或使用PM2后台运行
pm2 start trading_bot_improved.py --name crypto_bot --interpreter python

# 查看日志
pm2 logs crypto_bot
```

---

## 📁 项目结构

```
ds_trade/
├── trading_bot_improved.py      # ⭐ 改进版主程序（推荐）
├── multi_symbol_bot.py          # 多币种交易版本
├── backtester.py                # 回测工具
├── deepseek.py                  # 原始版本（币安）
├── deepseek_ok版本.py           # 原始版本（OKX）
├── config.yaml                  # 配置文件
├── .env                         # API密钥（需自己创建）
├── .env.example                 # 环境变量示例
├── requirements.txt             # Python依赖
├── IMPROVEMENT_SUGGESTIONS.md   # 改进建议文档
├── USER_GUIDE.md               # 详细使用指南
├── logs/                        # 日志目录
└── data/                        # 数据库目录
```

---

## 🎯 版本对比

| 功能 | 原始版本 | 改进版 |
|------|---------|--------|
| 基础交易 | ✅ | ✅ |
| AI分析 | ✅ | ✅ (增强) |
| 止损止盈 | ❌ | ✅ 自动设置 |
| 风险管理 | ❌ | ✅ 完整系统 |
| 日志记录 | 基础print | ✅ 专业日志系统 |
| 数据库 | ❌ | ✅ SQLite |
| Telegram通知 | ❌ | ✅ |
| 异常处理 | 基础 | ✅ 重试机制 |
| 技术指标 | 简单均线 | ✅ RSI/MACD/BB |
| 回测功能 | ❌ | ✅ |
| 多币种 | ❌ | ✅ |
| 配置管理 | 硬编码 | ✅ YAML配置 |

**强烈推荐使用改进版！**

---

## 📖 配置说明

### config.yaml 关键配置

```yaml
trading:
  exchange: binance      # 交易所：binance 或 okx
  symbol: "BTC/USDT"    # 交易对
  amount: 0.001         # 每次交易数量
  leverage: 10          # 杠杆倍数
  timeframe: "15m"      # K线周期
  test_mode: true       # ⚠️ 测试模式（改为false才会真实交易）

risk_management:
  max_daily_trades: 20      # 每日最大交易次数
  max_daily_loss: 100       # 每日最大亏损(USDT)
  max_drawdown: 0.2         # 最大回撤(20%)
  risk_per_trade: 0.02      # 单次交易风险(2%)
```

详细配置说明请查看 [USER_GUIDE.md](USER_GUIDE.md)

---

## 🔧 主要改进

### 第一阶段：安全与风险（已完成）
- ✅ API密钥验证
- ✅ 交易金额和风险限制
- ✅ 自动止损止盈订单
- ✅ 最大回撤保护
- ✅ 优化AI提示词（移除情感化内容）

### 第二阶段：稳定性（已完成）
- ✅ 完善的日志系统
- ✅ 异常处理和重试机制
- ✅ 交易记录数据库
- ✅ Telegram通知
- ✅ 系统健康检查

### 第三阶段：功能增强（已完成）
- ✅ 更多技术指标（RSI、MACD、布林带）
- ✅ 回测功能
- ✅ 性能统计面板
- ✅ 配置文件分离
- ✅ 增强AI提示词结构

### 第四阶段：优化扩展（已完成）
- ✅ 多币种支持
- ✅ 并行处理
- ✅ 缓存机制

详细改进说明请查看 [IMPROVEMENT_SUGGESTIONS.md](IMPROVEMENT_SUGGESTIONS.md)

---

## 📊 回测工具

测试策略在历史数据上的表现：

```bash
python backtester.py
```

功能：
- 历史数据回测
- 策略性能评估
- 权益曲线可视化
- 交易记录导出CSV

---

## 🛡️ 安全建议

1. **先测试后实盘**
   - 在 `test_mode: true` 下运行至少1周
   - 观察机器人行为是否符合预期
   - 验证风险控制是否生效

2. **从小额开始**
   - 初始只投入小额资金（如100 USDT）
   - 观察运行1-2周
   - 逐步增加资金

3. **设置合理参数**
   - 杠杆不要太高（建议5-10x）
   - 单次交易风险控制在1-2%
   - 每日亏损限制要严格

4. **持续监控**
   - 启用Telegram通知
   - 定期查看日志
   - 检查交易记录和性能

5. **API安全**
   - 不要启用提现权限
   - 设置IP白名单
   - 定期更换API密钥

---

## 📚 文档

- [USER_GUIDE.md](USER_GUIDE.md) - 详细使用指南
- [IMPROVEMENT_SUGGESTIONS.md](IMPROVEMENT_SUGGESTIONS.md) - 改进说明
- [视频教程](https://www.youtube.com/watch?v=Yv-AMVaWUVg) - 原始版本教程

---

## ❓ 常见问题

**Q: test_mode是什么？**
- `true`: 模拟模式，不会真实下单
- `false`: 实盘模式，会真实下单

**Q: 如何查看交易记录？**
```bash
sqlite3 data/trades.db
SELECT * FROM trades ORDER BY id DESC LIMIT 10;
```

**Q: 程序崩溃怎么办？**
查看 `logs/trading_bot.log` 日志文件排查问题

更多问题请查看 [USER_GUIDE.md](USER_GUIDE.md)

---

## 📝 免责声明

本软件仅供学习和研究使用。使用本软件进行交易的所有风险由用户自行承担。作者不对任何直接或间接的损失负责。

**请在充分理解风险的情况下谨慎使用！**

---

## 📄 许可证

MIT License

---

最后更新：2025-11-19
