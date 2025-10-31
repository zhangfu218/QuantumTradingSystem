import pandas as pd
import numpy as np

class TechnicalAnalysisAgent:
    def __init__(self):
        self.name = "Technical Analysis Agent"
    
    def analyze(self, data, symbol):
        """技术分析"""
        if data is None or len(data) < 50:
            return {'signal': 'HOLD', 'confidence': 0.5, 'reason': '数据不足'}
        
        # 计算技术指标
        indicators = self.calculate_indicators(data)
        
        # 生成信号
        signal, confidence, reason = self.generate_signal(indicators)
        
        return {
            'signal': signal,
            'confidence': confidence,
            'reason': reason,
            'indicators': indicators
        }
    
    def calculate_indicators(self, data):
        """计算技术指标"""
        closes = data['Close'].values
        
        # 简单实现几个关键指标
        price_trend = self.calculate_trend(closes)
        volatility = self.calculate_volatility(closes)
        momentum = self.calculate_momentum(closes)
        
        return {
            'price_trend': price_trend,
            'volatility': volatility,
            'momentum': momentum
        }
    
    def calculate_trend(self, prices):
        """计算价格趋势"""
        if len(prices) < 20:
            return 0
        
        short_ma = np.mean(prices[-10:])
        long_ma = np.mean(prices[-20:])
        
        if short_ma > long_ma:
            return 1  # 上涨趋势
        elif short_ma < long_ma:
            return -1  # 下跌趋势
        else:
            return 0  # 横盘
    
    def calculate_volatility(self, prices):
        """计算波动率"""
        if len(prices) < 2:
            return 0
        
        returns = np.diff(prices) / prices[:-1]
        return np.std(returns)
    
    def calculate_momentum(self, prices):
        """计算动量"""
        if len(prices) < 10:
            return 0
        
        return (prices[-1] - prices[-10]) / prices[-10]
    
    def generate_signal(self, indicators):
        """生成交易信号"""
        score = 0
        
        # 趋势得分
        score += indicators['price_trend'] * 0.4
        
        # 动量得分
        if indicators['momentum'] > 0.05:
            score += 0.3
        elif indicators['momentum'] < -0.05:
            score -= 0.3
        
        # 波动率调整（高波动率降低置信度）
        volatility_factor = max(0, 1 - indicators['volatility'] * 10)
        
        if score > 0.3:
            signal = "BUY"
            confidence = min(0.9, 0.5 + score * volatility_factor)
            reason = "强劲上涨趋势"
        elif score < -0.3:
            signal = "SELL"
            confidence = min(0.9, 0.5 - score * volatility_factor)
            reason = "明显下跌趋势"
        else:
            signal = "HOLD"
            confidence = 0.5
            reason = "趋势不明朗"
        
        return signal, confidence, reason