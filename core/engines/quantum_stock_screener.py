import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import asyncio
import logging

@dataclass
class StockScore:
    symbol: str
    name: str
    total_score: float
    technical_score: float
    fundamental_score: float
    sentiment_score: float
    recommendation: str
    confidence: float
    rank: int = 0

class QuantumStockScreener:
    """量子智能选股器 - 实时推荐50+股票"""
    
    def __init__(self, data_engine, ai_engine):
        self.data_engine = data_engine
        self.ai_engine = ai_engine
        self.factor_weights = self.initialize_factor_weights()
        self.logger = self.setup_logger()
    
    def setup_logger(self):
        logger = logging.getLogger('QuantumStockScreener')
        logger.setLevel(logging.INFO)
        return logger
    
    def initialize_factor_weights(self) -> Dict[str, float]:
        return {
            'technical': 0.25,
            'fundamental': 0.30,
            'sentiment': 0.15,
            'momentum': 0.10,
            'value': 0.10,
            'growth': 0.05,
            'quality': 0.05
        }
    
    async def screen_stocks(self, universe: List[str], strategy_type: str = "trend") -> List[StockScore]:
        self.logger.info(f"开始筛选{len(universe)}只股票")
        
        weights = self.adjust_weights_for_strategy(strategy_type)
        all_scores = []
        
        # 批量处理股票
        batch_size = 10
        for i in range(0, len(universe), batch_size):
            batch = universe[i:i + batch_size]
            batch_tasks = [self.score_stock(symbol, weights) for symbol in batch]
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            for result in batch_results:
                if isinstance(result, StockScore):
                    all_scores.append(result)
        
        # 排序并分配排名
        all_scores.sort(key=lambda x: x.total_score, reverse=True)
        for i, score in enumerate(all_scores):
            score.rank = i + 1
        
        return all_scores[:100]  # 返回前100只
    
    async def score_stock(self, symbol: str, weights: Dict[str, float]) -> Optional[StockScore]:
        try:
            # 获取股票数据
            stock_data = await self.get_stock_analysis_data(symbol)
            if not stock_data:
                return None
            
            # 多维度评分
            technical_score = self.calculate_technical_score(stock_data)
            fundamental_score = self.calculate_fundamental_score(stock_data)
            sentiment_score = self.calculate_sentiment_score(stock_data)
            momentum_score = self.calculate_momentum_score(stock_data)
            value_score = self.calculate_value_score(stock_data)
            growth_score = self.calculate_growth_score(stock_data)
            quality_score = self.calculate_quality_score(stock_data)
            
            # 计算总分
            total_score = (
                technical_score * weights['technical'] +
                fundamental_score * weights['fundamental'] +
                sentiment_score * weights['sentiment'] +
                momentum_score * weights['momentum'] +
                value_score * weights['value'] +
                growth_score * weights['growth'] +
                quality_score * weights['quality']
            )
            
            # 生成推荐
            recommendation, confidence = self.generate_recommendation(total_score)
            
            return StockScore(
                symbol=symbol,
                name=stock_data.get('name', symbol),
                total_score=total_score,
                technical_score=technical_score,
                fundamental_score=fundamental_score,
                sentiment_score=sentiment_score,
                recommendation=recommendation,
                confidence=confidence
            )
            
        except Exception as e:
            self.logger.error(f"评分股票{symbol}异常: {e}")
            return None
    
    def calculate_technical_score(self, stock_data: Dict) -> float:
        # 简化实现
        return np.random.uniform(0.3, 0.9)
    
    def calculate_fundamental_score(self, stock_data: Dict) -> float:
        return np.random.uniform(0.4, 0.95)
    
    def calculate_sentiment_score(self, stock_data: Dict) -> float:
        return np.random.uniform(0.2, 0.8)
    
    def generate_recommendation(self, total_score: float):
        if total_score >= 0.8:
            return "STRONG_BUY", total_score
        elif total_score >= 0.6:
            return "BUY", total_score
        elif total_score >= 0.4:
            return "HOLD", 0.5
        else:
            return "SELL", 1 - total_score
    
    def adjust_weights_for_strategy(self, strategy_type: str) -> Dict[str, float]:
        base_weights = self.factor_weights.copy()
        
        if strategy_type == "trend":
            base_weights.update({'technical': 0.35, 'momentum': 0.20, 'fundamental': 0.25})
        elif strategy_type == "value":
            base_weights.update({'value': 0.30, 'fundamental': 0.35, 'quality': 0.15})
        
        return base_weights