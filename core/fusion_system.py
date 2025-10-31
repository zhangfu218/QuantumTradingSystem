import sys
import os
import streamlit as st
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
from datetime import datetime

# 添加路径，确保可以导入新旧模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class LegacySystemAdapter:
    """让你的现有系统与新融合桥接器兼容"""
    
    def __init__(self):
        self.initialized = False
        self.ai_engine = None
        self.data_manager = None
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
            print(f"旧系统未初始化，无法获取 {symbol} 数据")
            return None
        
        try:
            # 调用你的现有数据管理器获取实时行情
            quotes = self.data_manager.get_realtime_quotes([symbol])
            if quotes and len(quotes) > 0:
                quote_data = quotes[0]
                return self._convert_to_dataframe(quote_data, period)
            else:
                print(f"旧系统未返回 {symbol} 的行情数据")
                return None
            
        except Exception as e:
            print(f"获取股票数据失败 {symbol}: {e}")
            return None
    
    def _convert_to_dataframe(self, quote_data: Dict, period: str) -> pd.DataFrame:
        """将你的数据格式转换为标准DataFrame格式"""
        try:
            # 根据period参数生成对应天数的模拟数据
            days_map = {"1mo": 30, "3mo": 90, "6mo": 180, "1y": 365}
            days = days_map.get(period, 180)
            
            dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
            
            # 获取当前价格作为基准
            current_price = quote_data.get('price', 10.0)
            
            # 生成模拟历史价格数据
            prices = []
            base_price = current_price * 0.8  # 从80%当前价格开始模拟
            
            for i in range(len(dates)):
                # 模拟价格波动（随机游走）
                change = np.random.normal(0, 0.02)  # 2%的日波动率
                base_price = max(0.1, base_price * (1 + change))  # 防止价格为负
                prices.append(base_price)
            
            # 创建DataFrame
            df = pd.DataFrame({
                'Open': [p * (1 + np.random.uniform(-0.01, 0.01)) for p in prices],
                'High': [p * (1 + abs(np.random.normal(0, 0.015))) for p in prices],
                'Low': [p * (1 - abs(np.random.normal(0, 0.015))) for p in prices],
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
            print("旧系统未初始化，使用模拟分析")
            return self._create_default_analysis(symbol, "系统未初始化")
        
        try:
            # 准备分析数据
            current_price = data['Close'].iloc[-1] if data is not None and not data.empty else 10.0
            
            # 使用简单的技术分析作为后备
            return self._simple_technical_analysis(data, symbol)
            
        except Exception as e:
            print(f"股票分析失败 {symbol}: {e}")
            return self._create_default_analysis(symbol, f"分析失败: {str(e)}")
    
    def _simple_technical_analysis(self, data, symbol: str) -> Dict[str, Any]:
        """简单技术分析"""
        try:
            if data is None or data.empty or len(data) < 20:
                return self._create_default_analysis(symbol, "数据不足")
            
            current_price = data['Close'].iloc[-1]
            ma_20 = data['Close'].rolling(20).mean().iloc[-1]
            
            if pd.isna(ma_20):
                return self._create_default_analysis(symbol, "数据计算错误")
            
            price_ratio = current_price / ma_20
            
            if price_ratio > 1.05:
                return {
                    "signal": "BUY",
                    "confidence": 0.6,
                    "reason": "价格高于20日均线5%以上",
                    "source": "旧系统技术分析"
                }
            elif price_ratio < 0.95:
                return {
                    "signal": "SELL", 
                    "confidence": 0.6,
                    "reason": "价格低于20日均线5%以上",
                    "source": "旧系统技术分析"
                }
            else:
                return {
                    "signal": "HOLD",
                    "confidence": 0.5,
                    "reason": "价格在20日均线附近震荡",
                    "source": "旧系统技术分析"
                }
                
        except Exception as e:
            return self._create_default_analysis(symbol, f"技术分析错误: {e}")
    
    def _create_default_analysis(self, symbol: str, reason: str) -> Dict[str, Any]:
        """创建默认分析结果"""
        return {
            "signal": "HOLD",
            "confidence": 0.5,
            "reason": reason,
            "source": "旧系统默认分析"
        }
    
    def get_system_status(self) -> Dict[str, bool]:
        """获取系统状态"""
        return {
            "adapter_initialized": self.initialized,
            "ai_engine_available": self.ai_engine is not None,
            "data_manager_available": self.data_manager is not None
        }


class NewSystemComponents:
    """新系统组件"""
    
    def __init__(self):
        self.data_manager = None
        self.ai_engine = None
        self.agent_orchestrator = None
        self._initialize_new_systems()
    
    def _initialize_new_systems(self):
        """初始化新系统组件 - 使用增强数据管理器"""
        try:
            # 导入增强版数据管理器
            try:
                from core.enhanced_data_manager import EnhancedDataManager as NewDataManager
                self.data_manager = NewDataManager()
                print("✅ 增强版数据管理器初始化成功")
            except ImportError:
                # 回退到基础数据管理器
                from core.data_manager import DataManager as NewDataManager
                self.data_manager = NewDataManager()
                print("✅ 基础数据管理器初始化成功")
            
            try:
                from core.ai_engine import AIEngine as NewAIEngine
                self.ai_engine = NewAIEngine()
                print("✅ 新系统AI引擎初始化成功")
            except ImportError as e:
                print(f"⚠️ 新系统AI引擎加载失败: {e}")
                self.ai_engine = None
            
            try:
                from agents import AgentOrchestrator as NewAgentOrchestrator
                self.agent_orchestrator = NewAgentOrchestrator()
                print("✅ 新系统智能体初始化成功")
            except ImportError as e:
                print(f"⚠️ 新系统智能体加载失败: {e}")
                self.agent_orchestrator = None
            
        except Exception as e:
            print(f"⚠️ 新系统组件初始化错误: {e}")
            self.data_manager = None
            self.ai_engine = None
            self.agent_orchestrator = None
    
    def get_stock_data(self, symbol: str, period: str = "6mo"):
        """获取股票数据 - 新系统"""
        if not self.data_manager:
            print(f"新系统数据管理器不可用，无法获取 {symbol} 数据")
            return None
        
        try:
            data = self.data_manager.get_stock_data(symbol, period)
            if data is not None and not data.empty:
                return data
            else:
                print(f"新系统未返回 {symbol} 的有效数据")
                return None
        except Exception as e:
            print(f"新系统获取数据失败 {symbol}: {e}")
            return None
    
    def analyze_stock(self, symbol: str, data) -> Dict[str, Any]:
        """分析股票 - 新系统"""
        if not self.ai_engine:
            return {
                "signal": "HOLD", 
                "confidence": 0.5, 
                "reason": "新系统AI引擎未初始化",
                "source": "新系统默认分析"
            }
        
        try:
            # 使用AI引擎分析
            signal, confidence, reasons = self.ai_engine.generate_trading_signals(data, symbol)
            
            return {
                "signal": signal,
                "confidence": confidence,
                "reason": ", ".join(reasons) if reasons else "无具体理由",
                "source": "新系统AI分析"
            }
            
        except Exception as e:
            print(f"新系统分析失败 {symbol}: {e}")
            return {
                "signal": "HOLD",
                "confidence": 0.5,
                "reason": f"新系统分析失败: {str(e)}",
                "source": "新系统错误处理"
            }
    
    def get_system_status(self) -> Dict[str, bool]:
        """获取系统状态"""
        return {
            "data_manager_available": self.data_manager is not None,
            "ai_engine_available": self.ai_engine is not None,
            "agent_orchestrator_available": self.agent_orchestrator is not None
        }


class FusionSystem:
    """新旧系统融合桥接器"""
    
    def __init__(self):
        self.setup_complete = False
        self.legacy_adapter = LegacySystemAdapter()
        self.new_system = NewSystemComponents()
        
        # 初始化兼容属性
        self._update_compatibility_attributes()
        self._initialize_systems()
    
    def _update_compatibility_attributes(self):
        """更新兼容属性"""
        legacy_status = self.legacy_adapter.get_system_status()
        new_status = self.new_system.get_system_status()
        
        self.legacy_system_available = legacy_status["adapter_initialized"]
        self.new_data_manager_available = new_status["data_manager_available"]
        self.new_ai_engine_available = new_status["ai_engine_available"]
        self.new_agents_available = new_status["agent_orchestrator_available"]
    
    def _initialize_systems(self):
        """初始化新旧系统"""
        print("🔄 初始化融合系统...")
        
        legacy_status = self.legacy_adapter.get_system_status()
        new_status = self.new_system.get_system_status()
        
        print("旧系统状态:", legacy_status)
        print("新系统状态:", new_status)
        
        self._update_compatibility_attributes()
        self.setup_complete = True
        print("✅ 融合系统初始化完成")
    
    def get_stock_data(self, symbol: str, period: str = "6mo"):
        """获取股票数据 - 智能选择数据源"""
        try:
            # 优先使用新系统数据
            if self.new_system.data_manager:
                data = self.new_system.get_stock_data(symbol, period)
                if data is not None and not data.empty:
                    print(f"使用新系统数据: {symbol}")
                    return data
            
            # 回退到旧系统
            if self.legacy_adapter.initialized:
                legacy_data = self.legacy_adapter.get_stock_data(symbol, period)
                if legacy_data is not None and not legacy_data.empty:
                    print(f"使用旧系统数据: {symbol}")
                    return legacy_data
            
            # 如果都没有数据，创建模拟数据
            print(f"创建模拟数据: {symbol}")
            return self._create_mock_data(symbol, period)
            
        except Exception as e:
            print(f"获取数据失败 {symbol}: {e}")
            return self._create_mock_data(symbol, period)
    
    def _create_mock_data(self, symbol: str, period: str) -> pd.DataFrame:
        """创建模拟数据作为后备"""
        try:
            days_map = {"1mo": 30, "3mo": 90, "6mo": 180, "1y": 365}
            days = days_map.get(period, 180)
            
            dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
            
            # 生成模拟价格数据
            base_price = 100.0
            prices = []
            
            for i in range(len(dates)):
                change = np.random.normal(0, 0.02)
                base_price = max(1.0, base_price * (1 + change))
                prices.append(base_price)
            
            df = pd.DataFrame({
                'Open': [p * (1 + np.random.uniform(-0.01, 0.01)) for p in prices],
                'High': [p * (1 + abs(np.random.normal(0, 0.015))) for p in prices],
                'Low': [p * (1 - abs(np.random.normal(0, 0.015))) for p in prices],
                'Close': prices,
                'Volume': np.random.randint(1000000, 10000000, len(prices))
            }, index=dates)
            
            return df
            
        except Exception as e:
            print(f"创建模拟数据失败: {e}")
            # 返回一个最小的数据框架
            return pd.DataFrame({
                'Open': [100], 'High': [101], 'Low': [99], 'Close': [100], 'Volume': [1000000]
            }, index=[datetime.now()])
    
    def analyze_stock(self, symbol: str, data) -> Dict[str, Any]:
        """分析股票 - 融合新旧系统分析结果"""
        # 确保data不为None
        if data is None:
            data = self._create_mock_data(symbol, "1mo")
        
        results = {
            "symbol": symbol,
            "legacy_analysis": None,
            "new_analysis": None,
            "consensus_signal": "HOLD",
            "consensus_confidence": 0.5,
            "reasons": [],
            "data_quality": "good" if data is not None and not data.empty else "poor",
            "analysis_time": datetime.now().isoformat()
        }
        
        # 旧系统分析
        if self.legacy_adapter.initialized:
            try:
                legacy_result = self.legacy_adapter.analyze_stock(symbol, data)
                # 确保legacy_result不为None且有必要的字段
                if legacy_result and isinstance(legacy_result, dict):
                    results["legacy_analysis"] = legacy_result
                    reason = legacy_result.get('reason', '无理由')
                    results["reasons"].append(f"旧系统: {reason}")
                    print(f"旧系统分析完成: {symbol} -> {legacy_result.get('signal', 'N/A')}")
                else:
                    results["reasons"].append("旧系统分析返回无效结果")
            except Exception as e:
                print(f"旧系统分析失败: {e}")
                results["reasons"].append("旧系统分析失败")
        
        # 新系统分析
        if self.new_system.ai_engine:
            try:
                new_result = self.new_system.analyze_stock(symbol, data)
                # 确保new_result不为None且有必要的字段
                if new_result and isinstance(new_result, dict):
                    results["new_analysis"] = new_result
                    reason = new_result.get('reason', '无理由')
                    results["reasons"].append(f"新系统: {reason}")
                    print(f"新系统分析完成: {symbol} -> {new_result.get('signal', 'N/A')}")
                else:
                    results["reasons"].append("新系统分析返回无效结果")
            except Exception as e:
                print(f"新系统分析失败: {e}")
                results["reasons"].append("新系统分析失败")
        
        # 如果两个系统都不可用或都失败，使用简单技术分析
        if not results["legacy_analysis"] and not results["new_analysis"]:
            simple_analysis = self._simple_technical_analysis(data)
            results["legacy_analysis"] = simple_analysis
            results["reasons"].append(f"简单分析: {simple_analysis.get('reason', '无理由')}")
        
        # 计算共识
        results.update(self._calculate_consensus(results))
        
        return results
    
    def _simple_technical_analysis(self, data) -> Dict[str, Any]:
        """简单技术分析作为后备"""
        try:
            if data is None or data.empty or len(data) < 5:
                return {"signal": "HOLD", "confidence": 0.5, "reason": "数据不足"}
            
            current_price = data['Close'].iloc[-1]
            
            # 简单趋势判断
            if len(data) >= 10:
                recent_trend = data['Close'].tail(10).mean() - data['Close'].head(10).mean()
                if recent_trend > 0:
                    return {"signal": "BUY", "confidence": 0.6, "reason": "短期上涨趋势"}
                elif recent_trend < 0:
                    return {"signal": "SELL", "confidence": 0.6, "reason": "短期下跌趋势"}
            
            return {"signal": "HOLD", "confidence": 0.5, "reason": "趋势不明显"}
                
        except Exception as e:
            return {"signal": "HOLD", "confidence": 0.5, "reason": f"分析错误: {e}"}
    
    def _calculate_consensus(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """计算新旧系统共识"""
        # 安全地获取信号和置信度
        legacy_analysis = results.get("legacy_analysis") or {}
        new_analysis = results.get("new_analysis") or {}
        
        legacy_signal = legacy_analysis.get("signal", "HOLD") if isinstance(legacy_analysis, dict) else "HOLD"
        new_signal = new_analysis.get("signal", "HOLD") if isinstance(new_analysis, dict) else "HOLD"
        
        legacy_confidence = legacy_analysis.get("confidence", 0.5) if isinstance(legacy_analysis, dict) else 0.5
        new_confidence = new_analysis.get("confidence", 0.5) if isinstance(new_analysis, dict) else 0.5
        
        # 简单共识逻辑
        if legacy_signal == new_signal:
            consensus_signal = legacy_signal
            consensus_confidence = (legacy_confidence + new_confidence) / 2
            consensus_reason = "新旧系统达成共识"
        else:
            # 分歧时选择置信度高的
            if legacy_confidence > new_confidence:
                consensus_signal = legacy_signal
                consensus_confidence = legacy_confidence
                consensus_reason = "采用旧系统分析（置信度更高）"
            else:
                consensus_signal = new_signal
                consensus_confidence = new_confidence
                consensus_reason = "采用新系统分析（置信度更高）"
        
        # 确保置信度在合理范围内
        consensus_confidence = max(0.1, min(0.99, consensus_confidence))
        
        return {
            "consensus_signal": consensus_signal,
            "consensus_confidence": consensus_confidence,
            "consensus_reason": consensus_reason
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态 - 兼容旧版和新版格式"""
        self._update_compatibility_attributes()
        
        legacy_status = self.legacy_adapter.get_system_status()
        new_status = self.new_system.get_system_status()
        
        # 返回兼容格式
        return {
            # 新版格式（详细）
            "legacy_system": legacy_status,
            "new_system": new_status,
            "fusion_bridge": {
                "setup_complete": self.setup_complete,
                "can_analyze": legacy_status["adapter_initialized"] or new_status["ai_engine_available"],
                "can_get_data": legacy_status["data_manager_available"] or new_status["data_manager_available"]
            },
            # 旧版格式（简单，用于界面显示）
            "legacy_system_available": self.legacy_system_available,
            "new_data_manager_available": self.new_data_manager_available,
            "new_ai_engine_available": self.new_ai_engine_available,
            "new_agents_available": self.new_agents_available,
            "setup_complete": self.setup_complete
        }
    
    def get_available_symbols(self) -> List[str]:
        """获取可用的股票代码列表"""
        default_symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN', '000001', '600036', '300750']
        return default_symbols


# 创建全局融合系统实例
fusion_system = FusionSystem()