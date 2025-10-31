import aiohttp
import asyncio
import json
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import hashlib
import logging

@dataclass
class AIAnalysisResult:
    """AI分析结果"""
    model: str
    symbol: str
    analysis_type: str
    summary: str
    recommendation: str  # STRONG_BUY, BUY, HOLD, SELL, STRONG_SELL
    confidence: float
    reasoning: str
    key_points: List[str]
    risk_factors: List[str]
    price_target: float
    stop_loss: float
    timestamp: datetime

class QuantumAIEngine:
    """量子AI引擎 - 支持四大模型并行分析"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.models = self.initialize_models()
        self.analysis_cache = {}
        self.logger = self.setup_logger()
    
    def setup_logger(self):
        logger = logging.getLogger('QuantumAIEngine')
        logger.setLevel(logging.INFO)
        return logger
    
    def initialize_models(self) -> Dict[str, Any]:
        """初始化AI模型"""
        models = {}
        ai_config = self.config.ai_config
        
        for model_id, model_config in ai_config.models.items():
            if model_config.get('enabled', False):
                models[model_id] = BaseAIModel(
                    name=model_config['name'],
                    api_key="",  # 从配置或环境变量获取
                    base_url=model_config['base_url'],
                    config=model_config
                )
        
        return models
    
    async def parallel_analysis(self, symbol: str, analysis_data: Dict[str, Any]) -> Dict[str, AIAnalysisResult]:
        """并行AI分析"""
        tasks = []
        
        for model_name, model in self.models.items():
            if model.is_available():
                task = self._analyze_with_model(model, model_name, symbol, analysis_data)
                tasks.append(task)
        
        # 并行执行所有AI分析
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        analysis_results = {}
        for result in results:
            if isinstance(result, AIAnalysisResult):
                analysis_results[result.model] = result
        
        return analysis_results
    
    async def _analyze_with_model(self, model, model_name: str, symbol: str, analysis_data: Dict) -> AIAnalysisResult:
        """使用特定模型进行分析"""
        try:
            # 生成分析提示
            prompt = self._generate_comprehensive_prompt(symbol, analysis_data)
            
            # 检查缓存
            cache_key = self._generate_cache_key(model_name, symbol, prompt)
            cached_result = self._get_cached_analysis(cache_key)
            
            if cached_result:
                return cached_result
            
            # 调用AI模型
            analysis_text = await model.analyze(prompt)
            analysis_result = self._parse_ai_response(analysis_text, model_name, symbol)
            
            # 缓存结果
            self._cache_analysis(cache_key, analysis_result)
            
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"{model_name} 分析异常: {e}")
            return self._create_error_result(model_name, symbol, str(e))
    
    def _generate_comprehensive_prompt(self, symbol: str, analysis_data: Dict) -> str:
        """生成综合分析提示词"""
        
        price_data = analysis_data.get('price_data', pd.DataFrame())
        technical_data = analysis_data.get('technical_data', {})
        fundamental_data = analysis_data.get('fundamental_data', {})
        news_data = analysis_data.get('news_data', [])
        market_data = analysis_data.get('market_data', {})
        
        prompt = f"""
作为顶级量化分析师，请对股票 {symbol} 进行全方位深度分析：

【核心交易数据】
当前价格: {price_data.get('close', 'N/A') if not price_data.empty else 'N/A'}
涨跌幅: {price_data.get('change_pct', 'N/A') if not price_data.empty else 'N/A'}
成交量: {price_data.get('volume', 'N/A') if not price_data.empty else 'N/A'}

【技术指标分析】
{self._format_technical_data(technical_data)}

【基本面数据】
{self._format_fundamental_data(fundamental_data)}

【市场情绪】
{self._format_news_sentiment(news_data)}

【宏观环境】
{self._format_market_data(market_data)}

请从以下维度进行专业分析：

1. 宏观经济因素（利率、通胀、GDP、政策导向）
2. 行业与政策因素（产业政策、竞争格局、生命周期）
3. 公司基本面（财务状况、成长性、估值水平）
4. 市场情绪与资金面（资金流向、投资者情绪、技术形态）

要求：
- 给出明确的投资建议（STRONG_BUY/BUY/HOLD/SELL/STRONG_SELL）
- 提供目标价位和止损价位
- 列出至少3个关键支撑点和3个风险因素
- 置信度评分（0-1）
- 详细推理过程

请以JSON格式返回分析结果，包含以下字段：
summary, recommendation, confidence, reasoning, key_points, risk_factors, price_target, stop_loss
"""
        return prompt
    
    def _format_technical_data(self, technical_data: Dict) -> str:
        """格式化技术数据"""
        lines = []
        if technical_data:
            lines.append(f"MA5: {technical_data.get('ma5', 'N/A')}")
            lines.append(f"MA20: {technical_data.get('ma20', 'N/A')}")
            lines.append(f"RSI: {technical_data.get('rsi', 'N/A')}")
            lines.append(f"MACD: {technical_data.get('macd', 'N/A')}")
            lines.append(f"布林带: [{technical_data.get('boll_lower', 'N/A')}, {technical_data.get('boll_upper', 'N/A')}]")
        return "\n".join(lines)
    
    def _parse_ai_response(self, response: str, model: str, symbol: str) -> AIAnalysisResult:
        """解析AI响应"""
        try:
            data = json.loads(response)
            
            return AIAnalysisResult(
                model=model,
                symbol=symbol,
                analysis_type="comprehensive",
                summary=data.get('summary', ''),
                recommendation=data.get('recommendation', 'HOLD'),
                confidence=float(data.get('confidence', 0.5)),
                reasoning=data.get('reasoning', ''),
                key_points=data.get('key_points', []),
                risk_factors=data.get('risk_factors', []),
                price_target=float(data.get('price_target', 0)),
                stop_loss=float(data.get('stop_loss', 0)),
                timestamp=datetime.now()
            )
        except:
            # 如果JSON解析失败，使用文本解析
            return self._parse_text_response(response, model, symbol)
    
    def _generate_cache_key(self, model: str, symbol: str, prompt: str) -> str:
        """生成缓存键"""
        content = f"{model}_{symbol}_{prompt}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _get_cached_analysis(self, cache_key: str) -> Optional[AIAnalysisResult]:
        """获取缓存的分析结果"""
        return self.analysis_cache.get(cache_key)
    
    def _cache_analysis(self, cache_key: str, analysis: AIAnalysisResult):
        """缓存分析结果"""
        self.analysis_cache[cache_key] = analysis
        
        # 限制缓存大小
        if len(self.analysis_cache) > 1000:
            oldest_key = next(iter(self.analysis_cache))
            del self.analysis_cache[oldest_key]

class BaseAIModel:
    """AI模型基类"""
    
    def __init__(self, name: str, api_key: str, base_url: str, config: Dict):
        self.name = name
        self.api_key = api_key
        self.base_url = base_url
        self.config = config
        self.available = bool(api_key)
    
    def is_available(self) -> bool:
        return self.available
    
    async def analyze(self, prompt: str) -> str:
        """分析接口"""
        raise NotImplementedError

# 具体模型实现...