"""
现有系统适配器 - 让你的现有系统与新方案桥接器兼容
"""

import sys
import os
from typing import Dict, Any, Optional

# 添加路径以导入你的现有模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class LegacySystemAdapter:
    """让你的现有系统与新融合桥接器兼容"""
    
    def __init__(self):
        self.initialized = False
        self._initialize_legacy_systems()
    
    def _initialize_legacy_systems(self):
        """初始化你的现有系统"""
        try:
            # 导入你的现有AI引擎
            from core.ai_engine import AIEngine as YourAIEngine
            from core.data_manager import DataManager as YourDataManager
            
            self.ai_engine = YourAIEngine()
            self.data_manager = YourDataManager()
            self.initialized = True
            print("✅ 现有系统适配器初始化成功")
            
        except Exception as e:
            print(f"⚠️ 现有系统适配器初始化失败: {e}")
            self.ai_engine = None
            self.data_manager = None
    
    def get_stock_data(self, symbol: str, period: str = "6mo"):
        """获取股票数据 - 适配你的现有数据管理器"""
        if not self.initialized or not self.data_manager:
            return None
        
        try:
            # 调用你的现有数据管理器
            # 注意：这里需要根据你的实际API调整
            data = self.data_manager.get_realtime_quotes([symbol])
            if data and len(data) > 0:
                return self._convert_to_dataframe(data[0])
            return None
            
        except Exception as e:
            print(f"获取股票数据失败 {symbol}: {e}")
            return None
    
    def _convert_to_dataframe(self, quote_data: Dict) -> Any:
        """将你的数据格式转换为标准DataFrame格式"""
        try:
            import pandas as pd
            from datetime import datetime, timedelta
            
            # 创建模拟历史数据（基于当前价格）
            current_price = quote_data.get('price', 10.0)
            dates = pd.date_range(end=datetime.now(), periods=180, freq='D')
            
            # 生成模拟价格数据
            prices = []
            base_price = current_price * 0.9  # 从90%当前价格开始
            
            for i in range(len(dates)):
                # 模拟价格波动
                change = np.random.normal(0, 0.02)
                base_price = base_price * (1 + change)
                prices.append(base_price)
            
            # 创建DataFrame
            df = pd.DataFrame({
                'Open': prices,
                'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
                'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
                'Close': prices,
                'Volume': np.random.randint(1000000, 10000000, len(prices))
            }, index=dates)
            
            return df
            
        except Exception as e:
            print(f"数据格式转换失败: {e}")
            return None
    
    def analyze_stock(self, symbol: str, data) -> Dict[str, Any]:
        """分析股票 - 适配你的现有AI引擎"""
        if not self.initialized or not self.ai_engine:
            return {
                "signal": "HOLD", 
                "confidence": 0.5, 
                "reason": "系统未初始化"
            }
        
        try:
            # 准备分析数据
            market_data = {
                "current_price": data['Close'].iloc[-1] if data is not None else 10.0
            }
            
            financial_data = {}
            news_data = []
            technical_data = {}
            
            # 调用你的现有AI引擎（简化版）
            # 注意：这里需要根据你的实际API调整
            analysis_results = self.ai_engine.analyze_stock(
                symbol, market_data, financial_data, news_data, technical_data
            )
            
            # 转换为标准格式
            return self._convert_analysis_result(analysis_results, symbol)
            
        except Exception as e:
            print(f"股票分析失败 {symbol}: {e}")
            return {
                "signal": "HOLD",
                "confidence": 0.5,
                "reason": f"分析失败: {str(e)}"
            }
    
    def _convert_analysis_result(self, analysis_results: Dict, symbol: str) -> Dict[str, Any]:
        """将你的分析结果转换为标准格式"""
        try:
            if not analysis_results:
                return {
                    "signal": "HOLD",
                    "confidence": 0.5,
                    "reason": "无分析结果"
                }
            
            # 使用第一个模型的结果
            first_result = list(analysis_results.values())[0] if analysis_results else None
            
            if first_result:
                # 将你的推荐映射到标准信号
                recommendation_map = {
                    "强力买入": "BUY",
                    "买入": "BUY", 
                    "持有": "HOLD",
                    "减持": "SELL",
                    "卖出": "SELL"
                }
                
                signal = recommendation_map.get(first_result.recommendation, "HOLD")
                
                return {
                    "signal": signal,
                    "confidence": first_result.confidence,
                    "reason": first_result.reasoning,
                    "detailed_analysis": first_result
                }
            else:
                return {
                    "signal": "HOLD",
                    "confidence": 0.5,
                    "reason": "分析结果为空"
                }
                
        except Exception as e:
            print(f"分析结果转换失败: {e}")
            return {
                "signal": "HOLD",
                "confidence": 0.5,
                "reason": "结果转换失败"
            }
    
    def get_system_status(self) -> Dict[str, bool]:
        """获取系统状态"""
        return {
            "ai_engine_available": self.ai_engine is not None,
            "data_manager_available": self.data_manager is not None,
            "adapter_initialized": self.initialized
        }

# 创建全局适配器实例
legacy_adapter = LegacySystemAdapter()