from typing import Dict, List, Any
import re
from collections import Counter

class AdvancedSentimentAnalyzer:
    """高级新闻舆情分析器"""
    
    def __init__(self):
        self.sentiment_lexicon = self.load_sentiment_lexicon()
        self.sector_keywords = self.load_sector_keywords()
    
    def load_sentiment_lexicon(self) -> Dict[str, float]:
        return {
            '暴涨': 0.9, '大涨': 0.8, '利好': 0.8, '增长': 0.7, '突破': 0.6,
            '大跌': -0.9, '暴跌': -0.9, '利空': -0.8, '下降': -0.7, '跌破': -0.6,
            '看好': 0.5, '看空': -0.5, '超预期': 0.8, '不及预期': -0.8
        }
    
    def load_sector_keywords(self) -> Dict[str, List[str]]:
        return {
            'technology': ['科技', '互联网', '软件', '硬件', '芯片', '半导体', '5G'],
            'finance': ['银行', '保险', '证券', '金融', '信贷', '利率'],
            'healthcare': ['医药', '医疗', '疫苗', '医院', '生物', '制药'],
            'consumer': ['消费', '零售', '电商', '白酒', '食品', '饮料'],
            'energy': ['能源', '石油', '煤炭', '新能源', '光伏', '风电']
        }
    
    def analyze_news_sentiment(self, news_items: List[Dict]) -> Dict[str, Any]:
        overall_sentiment = 0.0
        sector_impacts = {}
        
        for news in news_items:
            content = f"{news.get('title', '')} {news.get('content', '')}"
            news_sentiment = self.analyze_single_news(content)
            overall_sentiment += news_sentiment['score']
            
            for sector, impact in news_sentiment['sector_impact'].items():
                sector_impacts[sector] = sector_impacts.get(sector, 0) + impact
        
        return {
            'overall_sentiment': self.normalize_sentiment(overall_sentiment),
            'sector_impacts': sector_impacts,
            'news_count': len(news_items),
            'confidence_score': min(1.0, len(news_items) * 0.1)
        }
    
    def analyze_single_news(self, content: str) -> Dict[str, Any]:
        words = content.split()
        sentiment_score = 0.0
        sentiment_words = 0
        
        for word in words:
            if word in self.sentiment_lexicon:
                sentiment_score += self.sentiment_lexicon[word]
                sentiment_words += 1
        
        # 计算行业影响
        sector_impact = {}
        content_lower = content.lower()
        for sector, keywords in self.sector_keywords.items():
            keyword_count = sum(1 for keyword in keywords if keyword in content_lower)
            if keyword_count > 0:
                sector_impact[sector] = keyword_count * 0.1
        
        normalized_score = sentiment_score / max(1, sentiment_words)
        
        return {
            'score': normalized_score,
            'sector_impact': sector_impact,
            'word_count': sentiment_words
        }
    
    def normalize_sentiment(self, score: float) -> float:
        return max(-1.0, min(1.0, score))