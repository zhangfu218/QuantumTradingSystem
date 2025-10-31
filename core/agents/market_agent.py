import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime

class MarketAnalysisAgent:
    """市场分析智能体"""
    
    def __init__(self):
        self.name = "Market Analysis Agent"
        self.analysis_methods = [
            "trend_analysis",
            "volatility_analysis",
            "momentum_analysis",
            "volume_analysis"
        ]
    
    def analyze(self, data, symbol):
        """市场分析"""
        try:
            if data is None or data.empty:
                return {
                    'signal': 'HOLD',
                    'confidence': 0.5,
                    'reason': '数据不足',
                    'agent_type': 'market'
                }
            
            analysis_results = {}
            
            # 趋势分析
            trend = self._trend_analysis(data)
            analysis_results['trend'] = trend
            
            # 波动率分析
            volatility = self._volatility_analysis(data)
            analysis_results['volatility'] = volatility
            
            # 动量分析
            momentum = self._momentum_analysis(data)
            analysis_results['momentum'] = momentum
            
            # 成交量分析
            volume = self._volume_analysis(data)
            analysis_results['volume'] = volume
            
            # 生成市场信号
            signal, confidence, reason = self._generate_market_signal(analysis_results)
            
            return {
                'signal': signal,
                'confidence': confidence,
                'reason': reason,
                'market_details': analysis_results,
                'agent_type': 'market'
            }
            
        except Exception as e:
            print(f"市场分析失败: {e}")
            return {
                'signal': 'HOLD',
                'confidence': 0.5,
                'reason': f'市场分析错误: {str(e)}',
                'agent_type': 'market'
            }
    
    def _trend_analysis(self, data) -> Dict:
        """趋势分析"""
        if len(data) < 20:
            return {'score': 0.5, 'trend': '不明', 'strength': 0}
        
        closes = data['Close']
        
        # 计算不同周期的移动平均
        ma_short = closes.rolling(10).mean().iloc[-1]
        ma_medium = closes.rolling(20).mean().iloc[-1]
        ma_long = closes.rolling(50).mean().iloc[-1]
        
        current_price = closes.iloc[-1]
        
        # 趋势判断
        trend_score = 0
        reasons = []
        
        # 短期趋势
        if current_price > ma_short:
            trend_score += 0.2
            reasons.append("价格在短期均线上方")
        else:
            trend_score -= 0.2
            reasons.append("价格在短期均线下方")
        
        # 中期趋势
        if current_price > ma_medium:
            trend_score += 0.3
            reasons.append("价格在中期均线上方")
        else:
            trend_score -= 0.3
            reasons.append("价格在中期均线下方")
        
        # 长期趋势
        if current_price > ma_long:
            trend_score += 0.3
            reasons.append("价格在长期均线上方")
        else:
            trend_score -= 0.3
            reasons.append("价格在长期均线下方")
        
        # 均线排列
        if ma_short > ma_medium > ma_long:
            trend_score += 0.2
            reasons.append("均线多头排列")
        elif ma_short < ma_medium < ma_long:
            trend_score -= 0.2
            reasons.append("均线空头排列")
        
        # 转换为0-1分数
        trend_normalized = (trend_score + 1) / 2
        
        # 趋势强度
        trend_strength = abs(trend_score)
        
        return {
            'score': round(trend_normalized, 3),
            'trend': '上涨' if trend_score > 0.1 else '下跌' if trend_score < -0.1 else '震荡',
            'strength': round(trend_strength, 3),
            'ma_short': round(ma_short, 2),
            'ma_medium': round(ma_medium, 2),
            'ma_long': round(ma_long, 2),
            'reasons': reasons
        }
    
    def _volatility_analysis(self, data) -> Dict:
        """波动率分析"""
        if len(data) < 2:
            return {'score': 0.5, 'volatility': '中等', 'level': 0}
        
        returns = data['Close'].pct_change().dropna()
        volatility = returns.std()
        
        # 波动率评分（中等波动率得分最高）
        if volatility < 0.01:
            vol_score = 0.4  # 低波动率
            vol_level = '低'
        elif volatility < 0.03:
            vol_score = 0.7  # 中等波动率（理想）
            vol_level = '中等'
        elif volatility < 0.05:
            vol_score = 0.5  # 较高波动率
            vol_level = '较高'
        else:
            vol_score = 0.3  # 高波动率
            vol_level = '高'
        
        return {
            'score': round(vol_score, 3),
            'volatility': vol_level,
            'level': round(volatility, 4),
            'description': f'波动率{vol_level}，{"适合交易" if vol_level == "中等" else "需谨慎"}'
        }
    
    def _momentum_analysis(self, data) -> Dict:
        """动量分析"""
        if len(data) < 20:
            return {'score': 0.5, 'momentum': '中性', 'strength': 0}
        
        closes = data['Close']
        
        # 计算动量指标
        momentum_5 = (closes.iloc[-1] / closes.iloc[-5] - 1) * 100
        momentum_10 = (closes.iloc[-1] / closes.iloc[-10] - 1) * 100
        momentum_20 = (closes.iloc[-1] / closes.iloc[-20] - 1) * 100
        
        # 综合动量
        avg_momentum = (momentum_5 + momentum_10 + momentum_20) / 3
        
        # 动量评分
        if avg_momentum > 5:
            momentum_score = 0.8
            momentum_desc = '强势'
        elif avg_momentum > 2:
            momentum_score = 0.7
            momentum_desc = '较强'
        elif avg_momentum > -2:
            momentum_score = 0.5
            momentum_desc = '中性'
        elif avg_momentum > -5:
            momentum_score = 0.3
            momentum_desc = '较弱'
        else:
            momentum_score = 0.2
            momentum_desc = '弱势'
        
        return {
            'score': round(momentum_score, 3),
            'momentum': momentum_desc,
            'strength': round(avg_momentum, 2),
            'momentum_5': round(momentum_5, 2),
            'momentum_10': round(momentum_10, 2),
            'momentum_20': round(momentum_20, 2)
        }
    
    def _volume_analysis(self, data) -> Dict:
        """成交量分析"""
        if len(data) < 20:
            return {'score': 0.5, 'volume_trend': '中性', 'description': '数据不足'}
        
        volumes = data['Volume']
        closes = data['Close']
        
        # 成交量趋势
        volume_ma_5 = volumes.rolling(5).mean().iloc[-1]
        volume_ma_20 = volumes.rolling(20).mean().iloc[-1]
        
        current_volume = volumes.iloc[-1]
        price_change = (closes.iloc[-1] / closes.iloc[-2] - 1) * 100
        
        volume_score = 0.5
        reasons = []
        
        # 成交量放大
        if current_volume > volume_ma_20 * 1.5:
            if price_change > 0:
                volume_score = 0.8
                reasons.append("放量上涨，积极信号")
            else:
                volume_score = 0.3
                reasons.append("放量下跌，谨慎信号")
        elif current_volume > volume_ma_5:
            volume_score = 0.6
            reasons.append("成交量温和放大")
        elif current_volume < volume_ma_20 * 0.7:
            volume_score = 0.4
            reasons.append("成交量萎缩")
        else:
            volume_score = 0.5
            reasons.append("成交量正常")
        
        # 量价配合
        if (price_change > 0 and current_volume > volume_ma_5) or (price_change < 0 and current_volume < volume_ma_5):
            volume_score += 0.1
            reasons.append("量价配合良好")
        else:
            volume_score -= 0.1
            reasons.append("量价背离")
        
        volume_score = max(0.1, min(0.9, volume_score))
        
        return {
            'score': round(volume_score, 3),
            'volume_trend': '积极' if volume_score > 0.6 else '消极' if volume_score < 0.4 else '中性',
            'current_vs_avg': round(current_volume / volume_ma_20, 2),
            'description': '; '.join(reasons)
        }
    
    def _generate_market_signal(self, analysis_results: Dict) -> tuple:
        """生成市场信号"""
        # 加权计算市场总分
        weights = {
            'trend': 0.3,
            'momentum': 0.25,
            'volume': 0.25,
            'volatility': 0.2
        }
        
        total_score = 0
        for key, result in analysis_results.items():
            total_score += result['score'] * weights.get(key, 0.25)
        
        # 生成信号
        if total_score > 0.7:
            signal = "BUY"
            confidence = min(0.9, 0.6 + total_score * 0.3)
            reason = "市场技术面强劲，建议买入"
        elif total_score > 0.6:
            signal = "BUY"
            confidence = 0.65
            reason = "市场技术面偏强"
        elif total_score > 0.4:
            signal = "HOLD"
            confidence = 0.5
            reason = "市场技术面中性"
        elif total_score > 0.3:
            signal = "SELL"
            confidence = 0.65
            reason = "市场技术面偏弱"
        else:
            signal = "SELL"
            confidence = min(0.9, 0.6 + (1 - total_score) * 0.3)
            reason = "市场技术面疲弱，建议卖出"
        
        return signal, confidence, reason