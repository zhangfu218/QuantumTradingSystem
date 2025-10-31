"""
融合系统桥接器 - 提供向后兼容的接口
"""

import sys
import os

# 添加路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from core.fusion_system import fusion_system
    
    # 提供向后兼容的接口
    fusion_bridge = fusion_system
    
    # 导出相同的接口
    def get_stock_data(symbol, period="6mo"):
        return fusion_system.get_stock_data(symbol, period)
    
    def analyze_stock(symbol, data):
        return fusion_system.analyze_stock(symbol, data)
    
    def get_system_status():
        return fusion_system.get_system_status()
    
    def get_available_symbols():
        return fusion_system.get_available_symbols()
    
    print("✅ 融合桥接器初始化成功")
    
except Exception as e:
    print(f"❌ 融合桥接器初始化失败: {e}")
    
    # 提供后备实现
    class FallbackFusionBridge:
        def __init__(self):
            self.setup_complete = False
            self.legacy_system_available = False
            self.new_data_manager_available = False
            self.new_ai_engine_available = False
            self.new_agents_available = False
        
        def get_stock_data(self, symbol, period="6mo"):
            return None
        
        def analyze_stock(self, symbol, data):
            return {
                "symbol": symbol,
                "consensus_signal": "HOLD",
                "consensus_confidence": 0.5,
                "reasons": ["系统初始化失败"]
            }
        
        def get_system_status(self):
            return {
                "legacy_system_available": False,
                "new_data_manager_available": False,
                "new_ai_engine_available": False,
                "new_agents_available": False,
                "setup_complete": False
            }
        
        def get_available_symbols(self):
            return ['AAPL', 'MSFT', 'GOOGL']
    
    fusion_bridge = FallbackFusionBridge()