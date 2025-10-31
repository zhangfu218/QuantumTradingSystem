import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta
import requests
from textblob import TextBlob

class SentimentAnalysisAgent:
    """情感分析智能体"""
    
    def __init__(self):
        self.name = "Sentiment Analysis Agent"
        self.sentiment_sources = ['news', 'social_media', 'market_sentiment']
    
    def analyze(self, data, symbol, news_data=None):
        """情感分析"""
        try:
            if news_data is None:
                news_data = self._get_sample_news(symbol)
            
            sentiment_results = {}
            
            # 新闻情感分析
            news_sentiment = self._analyze_news_sentiment(news_data)
            sentiment_results['news_sentiment'] = news_sentiment
            
            # 社交媒体情感分析
            social_sentiment = self._analyze_social_sentiment(symbol)
            sentiment_results['social_sentiment'] = social_sentiment
            
            # 市场整体情感分析
            market_sentiment = self._analyze_market_sentiment(symbol, data)
            sentiment_results['market_sentiment'] = market_sentiment
            
            # 生成综合情感信号
            signal, confidence, reason = self._generate_sentiment_signal(sentiment_results)
            
            return {
                'signal': signal,
                'confidence': confidence,
                'reason': reason,
                'sentiment_details': sentiment_results,
                'agent_type': 'sentiment'
            }
            
        except Exception as e:
            print(f"情感分析失败: {e}")
            return {
                'signal': 'HOLD',
                'confidence': 0.5,
                'reason': f'情感分析错误: {str(e)}',
                'agent_type': 'sentiment'
            }
    
    def _analyze_news_sentiment(self, news_data: List[Dict]) -> Dict:
        """分析新闻情感"""
        if not news_data:
            return {'score': 0.5, 'count': 0, 'sentiment': '中性'}
        
        sentiment_scores = []
        for news in news_data:
            text = f"{news.get('title', '')} {news.get('content', '')}"
            sentiment = self._calculate_text_sentiment(text)
            sentiment_scores.append(sentiment)
        
        avg_sentiment = np.mean(sentiment_scores) if sentiment_scores else 0
        sentiment_score = (avg_sentiment + 1) / 2  # 转换为0-1范围
        
        return {
            'score': round(sentiment_score, 3),
            'count': len(news_data),
            'sentiment': '积极' if sentiment_score > 0.6 else '消极' if sentiment_score < 0.4 else '中性',
            'avg_sentiment': round(avg_sentiment, 3)
        }
    
    def _analyze_social_sentiment(self, symbol: str) -> Dict:
        """分析社交媒体情感（模拟）"""
        # 在实际应用中，这里应该调用社交媒体API
        sentiment_score = np.random.uniform(0.3, 0.7)
        
        return {
            'score': round(sentiment_score, 3),
            'sentiment': '积极' if sentiment_score > 0.6 else '消极' if sentiment_score < 0.4 else '中性',
            'source': '模拟数据'
        }
    
    def _analyze_market_sentiment(self, symbol: str, market_data) -> Dict:
        """分析市场整体情感"""
        if market_data is None or market_data.empty:
            return {'score': 0.5, 'sentiment': '中性'}
        
        try:
            # 基于价格走势判断市场情感
            if len(market_data) >= 10:
                recent_trend = market_data['Close'].tail(10).pct_change().mean()
                volatility = market_data['Close'].pct_change().std()
                
                # 趋势得分
                trend_score = 0.5 + recent_trend * 10  # 放大趋势影响
                trend_score = max(0.1, min(0.9, trend_score))
                
                # 波动率调整（高波动率降低置信度）
                volatility_penalty = max(0, 1 - volatility * 20)
                sentiment_score = 0.5 * volatility_penalty + trend_score * 0.5
                
                sentiment_score = max(0.1, min(0.9, sentiment_score))
                
                return {
                    'score': round(sentiment_score, 3),
                    'sentiment': '积极' if sentiment_score > 0.6 else '消极' if sentiment_score < 0.4 else '中性',
                    'trend': '上涨' if recent_trend > 0 else '下跌',
                    'volatility': round(volatility, 4)
                }
            else:
                return {'score': 0.5, 'sentiment': '中性'}
                
        except Exception as e:
            print(f"市场情感分析失败: {e}")
            return {'score': 0.5, 'sentiment': '中性'}
    
    def _calculate_text_sentiment(self, text: str) -> float:
        """计算文本情感得分"""
        try:
            # 使用TextBlob进行情感分析
            analysis = TextBlob(text)
            # 返回-1到1的情感得分
            return analysis.sentiment.polarity
        except:
            # 如果分析失败，返回中性
            return 0
    
    def _generate_sentiment_signal(self, sentiment_results: Dict) -> tuple:
        """生成情感信号"""
        # 加权计算情感总分
        weights = {
            'news_sentiment': 0.4,
            'social_sentiment': 0.3,
            'market_sentiment': 0.3
        }
        
        total_score = 0
        for key, result in sentiment_results.items():
            total_score += result['score'] * weights.get(key, 0.33)
        
        # 生成信号
        if total_score > 0.7:
            signal = "BUY"
            confidence = min(0.9, 0.5 + total_score * 0.4)
            reason = "市场情绪积极，建议买入"
        elif total_score > 0.6:
            signal = "BUY"
            confidence = 0.6
            reason = "市场情绪偏积极"
        elif total_score > 0.4:
            signal = "HOLD"
            confidence = 0.5
            reason = "市场情绪中性"
        elif total_score > 0.3:
            signal = "SELL"
            confidence = 0.6
            reason = "市场情绪偏消极"
        else:
            signal = "SELL"
            confidence = min(0.9, 0.5 + (1 - total_score) * 0.4)
            reason = "市场情绪消极，建议卖出"
        
        return signal, confidence, reason
    
    def _get_sample_news(self, symbol: str) -> List[Dict]:
        """获取示例新闻数据（模拟）"""
        news_templates = [
            f"{symbol}发布强劲财报，业绩超预期",
            f"{symbol}获得机构增持评级",
            f"{symbol}行业政策利好频出",
            f"{symbol}技术突破引发市场关注",
            f"{symbol}面临市场竞争压力",
            f"{symbol}业绩不及预期"
        ]
        
        news_data = []
        for i in range(5):  # 生成5条模拟新闻
            template = np.random.choice(news_templates)
            sentiment = np.random.uniform(-0.5, 0.5)  # 随机情感
            
            news_data.append({
                'title': template,
                'content': f"{template}，详细内容...",
                'sentiment_score': sentiment,
                'timestamp': datetime.now() - timedelta(hours=i)
            })
        
        return news_data