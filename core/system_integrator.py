import asyncio
from typing import Dict, Any
import logging

class SystemIntegrator:
    """系统集成管理器 - 统一管理所有组件"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.components = {}
        self.logger = self.setup_logger()
    
    def setup_logger(self):
        logger = logging.getLogger('SystemIntegrator')
        logger.setLevel(logging.INFO)
        return logger
    
    async def initialize_system(self):
        """一键初始化所有系统组件"""
        self.logger.info("开始初始化量子交易系统...")
        
        try:
            # 1. 初始化内存管理器
            from utils.memory_manager import SmartMemoryManager
            self.components['memory_manager'] = SmartMemoryManager(
                self.config.system_config.memory_config
            )
            
            # 2. 初始化数据引擎
            from core.engines.enhanced_data_engine import EnhancedDataEngine
            self.components['data_engine'] = EnhancedDataEngine(
                self.config, self.components['memory_manager']
            )
            
            # 3. 初始化AI引擎
            from core.engines.robust_ai_engine import RobustAIEngine
            self.components['ai_engine'] = RobustAIEngine(self.config)
            
            # 4. 初始化分析器
            from core.analyzers.advanced_sentiment import AdvancedSentimentAnalyzer
            from core.analyzers.pattern_recognizer import AdvancedPatternRecognizer
            self.components['sentiment_analyzer'] = AdvancedSentimentAnalyzer()
            self.components['pattern_recognizer'] = AdvancedPatternRecognizer()
            
            # 5. 初始化选股器
            from core.engines.quantum_stock_screener import QuantumStockScreener
            self.components['stock_screener'] = QuantumStockScreener(
                self.components['data_engine'], self.components['ai_engine']
            )
            
            self.logger.info("✅ 系统初始化完成")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ 系统初始化失败: {e}")
            return False
    
    async def get_stock_recommendations(self, count: int = 50) -> list:
        """获取股票推荐"""
        # 生成测试股票池
        test_universe = [f"{i:06d}.SZ" for i in range(1, 201)]
        scores = await self.components['stock_screener'].screen_stocks(test_universe)
        return scores[:count]
    
    async def get_ai_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取AI分析"""
        analysis_data = {
            'current_price': 10.5,
            'price_data': None,
            'technical_data': {}
        }
        return await self.components['ai_engine'].parallel_analysis(symbol, analysis_data)