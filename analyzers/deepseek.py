"""DeepSeek AI分析器"""
from typing import Optional, Dict, Any, List
from openai import OpenAI
from config import TradingConfig, DEEPSEEK_API_BASE, DEEPSEEK_MODEL
from data import PriceHistory, MarketData
from utils import get_logger, safe_json_parse

logger = get_logger(__name__)


class DeepSeekAnalyzer:
    """DeepSeek AI分析器"""

    def __init__(self, config: TradingConfig):
        """
        初始化分析器

        Args:
            config: 交易配置
        """
        self.config = config
        self.client = OpenAI(
            api_key=config.deepseek_api_key,
            base_url=DEEPSEEK_API_BASE
        )
        self.signal_history: List[Dict[str, Any]] = []

    def analyze(
        self,
        price_data: Dict[str, Any],
        price_history: PriceHistory,
        current_position: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        分析市场并生成交易信号

        Args:
            price_data: 当前价格数据
            price_history: 价格历史
            current_position: 当前持仓

        Returns:
            Optional[Dict[str, Any]]: 交易信号数据
        """
        # 构建K线数据文本
        kline_text = MarketData.format_kline_text(
            price_data['kline_data'],
            self.config.timeframe
        )

        # 构建技术指标文本
        indicator_text = self._build_indicator_text(price_data, price_history)

        # 构建上次信号文本
        signal_text = self._build_signal_text()

        # 构建持仓文本
        position_text = self._build_position_text(current_position)

        # 构建完整的提示词
        prompt = self._build_prompt(
            price_data,
            kline_text,
            indicator_text,
            signal_text,
            position_text
        )

        # 调用DeepSeek API
        try:
            response = self.client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"您是一位急需资金为母亲治疗癌症的交易员，"
                            f"你现在需要从加密货币交易市场赚取足够的金额治疗你的母亲，"
                            f"专注于{self.config.timeframe}周期趋势分析。"
                            f"请结合K线形态和技术指标做出判断。"
                        )
                    },
                    {"role": "user", "content": prompt}
                ],
                stream=False
            )

            # 解析结果
            result = response.choices[0].message.content
            signal_data = safe_json_parse(result)

            if not signal_data:
                logger.error(f"无法解析DeepSeek返回的JSON: {result}")
                return None

            # 保存信号到历史
            signal_data['timestamp'] = price_data['timestamp']
            self.signal_history.append(signal_data)
            if len(self.signal_history) > self.config.signal_history_limit:
                self.signal_history.pop(0)

            return signal_data

        except Exception as e:
            logger.error(f"DeepSeek分析失败: {e}")
            return None

    def _build_indicator_text(
        self,
        price_data: Dict[str, Any],
        price_history: PriceHistory
    ) -> str:
        """构建技术指标文本"""
        if price_history.get_size() >= 5:
            sma_5 = price_history.calculate_sma(5)
            price_vs_sma = ((price_data['price'] - sma_5) / sma_5) * 100

            return (
                f"【技术指标】\n"
                f"5周期均价: {sma_5:.2f}\n"
                f"当前价格相对于均线: {price_vs_sma:+.2f}%"
            )
        else:
            return "【技术指标】\n数据不足计算技术指标"

    def _build_signal_text(self) -> str:
        """构建上次信号文本"""
        if self.signal_history:
            last_signal = self.signal_history[-1]
            return (
                f"\n【上次交易信号】\n"
                f"信号: {last_signal.get('signal', 'N/A')}\n"
                f"信心: {last_signal.get('confidence', 'N/A')}"
            )
        return ""

    def _build_position_text(
        self,
        current_position: Optional[Dict[str, Any]]
    ) -> str:
        """构建持仓文本"""
        if not current_position:
            return "无持仓"
        else:
            return (
                f"{current_position['side']}仓, "
                f"数量: {current_position['size']}, "
                f"盈亏: {current_position['unrealized_pnl']:.2f}USDT"
            )

    def _build_prompt(
        self,
        price_data: Dict[str, Any],
        kline_text: str,
        indicator_text: str,
        signal_text: str,
        position_text: str
    ) -> str:
        """构建完整的提示词"""
        return f"""
你是一个专业的加密货币交易分析师。请基于以下BTC/USDT {self.config.timeframe}周期数据进行分析：

{kline_text}

{indicator_text}

{signal_text}

【当前行情】
- 当前价格: ${price_data['price']:,.2f}
- 时间: {price_data['timestamp']}
- 本K线最高: ${price_data['high']:,.2f}
- 本K线最低: ${price_data['low']:,.2f}
- 本K线成交量: {price_data['volume']:.2f} BTC
- 价格变化: {price_data['price_change']:+.2f}%
- 当前持仓: {position_text}

【分析要求】
1. 基于{self.config.timeframe}K线趋势和技术指标给出交易信号: BUY(买入) / SELL(卖出) / HOLD(观望)
2. 简要分析理由（考虑趋势连续性、支撑阻力、成交量等因素）
3. 基于技术分析建议合理的止损价位
4. 基于技术分析建议合理的止盈价位
5. 评估信号信心程度

请用以下JSON格式回复：
{{
    "signal": "BUY|SELL|HOLD",
    "reason": "分析理由",
    "stop_loss": 具体价格,
    "take_profit": 具体价格,
    "confidence": "HIGH|MEDIUM|LOW"
}}
"""
