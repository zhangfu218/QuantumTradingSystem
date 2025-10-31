# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
import json
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import requests
import sqlite3
import os
from dataclasses import dataclass
from enum import Enum
import hashlib
import pickle

class AIModelType(Enum):
    DEEPSEEK = "deepseek"
    QWEN = "qwen"
    CHATGPT = "chatgpt"
    GEMINI = "gemini"

@dataclass
class AIAnalysisResult:
    """AI分析结果数据结构"""
    symbol: str
    model_type: AIModelType
    recommendation: str  # 推荐: 强力买入, 买入, 持有, 减持, 卖出
    confidence: float  # 置信度 0-1
    target_price: float
    stop_loss: float
    reasoning: str
    risk_level: str  # 风险等级: 低, 中, 高
    position_suggestion: float  # 建议仓位比例
    holding_period: int  # 建议持有天数
    expected_return: float  # 预期收益率
    technical_indicators: Dict
    fundamental_analysis: Dict
    sentiment_analysis: Dict
    timestamp: datetime

@dataclass
class StockRecommendation:
    """股票推荐数据结构"""
    symbol: str
    name: str
    total_score: float
    technical_score: float
    fundamental_score: float
    sentiment_score: float
    recommendation: str
    confidence: float
    current_price: float
    change_rate: float
    ai_models_consensus: Dict  # 各模型推荐统计

class AIEngine:
    """AI引擎 - 集成四大AI模型，实现智能分析和决策"""
    
    def __init__(self, config_path="config/ai_config.json"):
        self.config = self.load_config(config_path)
        self.models = {}
        self.cache_enabled = True
        self.cache_ttl = 300  # 缓存5分钟
        self.analysis_cache = {}
        
        # 初始化AI模型
        self.initialize_models()
        
        # 启动缓存清理线程
        self.start_cache_cleanup_thread()
    
    def load_config(self, config_path):
        """加载AI配置"""
        default_config = {
            "models": {
                "deepseek": {
                    "enabled": True,
                    "api_key": "",
                    "base_url": "https://api.deepseek.com/v1",
                    "model": "deepseek-chat"
                },
                "qwen": {
                    "enabled": True,
                    "api_key": "",
                    "base_url": "https://dashscope.aliyuncs.com/api/v1",
                    "model": "qwen-turbo"
                },
                "chatgpt": {
                    "enabled": True,
                    "api_key": "",
                    "base_url": "https://api.openai.com/v1",
                    "model": "gpt-4"
                },
                "gemini": {
                    "enabled": True,
                    "api_key": "",
                    "base_url": "https://generativelanguage.googleapis.com/v1",
                    "model": "gemini-pro"
                }
            },
            "analysis_settings": {
                "max_concurrent_requests": 4,
                "request_timeout": 30,
                "retry_attempts": 3
            },
            "offline_mode": {
                "enabled": True,
                "fallback_to_technical": True
            }
        }
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                # 深度合并配置
                self.deep_update(default_config, user_config)
        except Exception as e:
            print(f"加载AI配置失败，使用默认配置: {e}")
        
        return default_config
    
    def deep_update(self, original, update):
        """深度更新字典"""
        for key, value in update.items():
            if isinstance(value, dict) and key in original and isinstance(original[key], dict):
                self.deep_update(original[key], value)
            else:
                original[key] = value
    
    def initialize_models(self):
        """初始化AI模型"""
        for model_type in AIModelType:
            model_config = self.config["models"][model_type.value]
            if model_config["enabled"] and model_config["api_key"]:
                try:
                    self.models[model_type] = self.create_model_client(model_type, model_config)
                    print(f"AI模型 {model_type.value} 初始化成功")
                except Exception as e:
                    print(f"AI模型 {model_type.value} 初始化失败: {e}")
            else:
                print(f"AI模型 {model_type.value} 未启用或未配置API密钥")
    
    def create_model_client(self, model_type: AIModelType, config: Dict):
        """创建AI模型客户端"""
        # 在实际应用中，这里会创建真实的API客户端
        # 目前返回模拟客户端
        return {
            "type": model_type,
            "config": config,
            "last_used": datetime.now()
        }
    
    def start_cache_cleanup_thread(self):
        """启动缓存清理线程"""
        def cleanup_worker():
            while True:
                try:
                    self.cleanup_expired_cache()
                    time.sleep(60)  # 每分钟清理一次
                except Exception as e:
                    print(f"缓存清理错误: {e}")
                    time.sleep(30)
        
        thread = threading.Thread(target=cleanup_worker, daemon=True)
        thread.start()
    
    def cleanup_expired_cache(self):
        """清理过期缓存"""
        current_time = datetime.now()
        expired_keys = []
        
        for key, (timestamp, _) in self.analysis_cache.items():
            if (current_time - timestamp).total_seconds() > self.cache_ttl:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.analysis_cache[key]
        
        if expired_keys:
            print(f"清理了 {len(expired_keys)} 个过期缓存")
    
    def get_cache_key(self, symbol: str, model_type: AIModelType, analysis_type: str) -> str:
        """生成缓存键"""
        key_str = f"{symbol}_{model_type.value}_{analysis_type}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get_cached_analysis(self, symbol: str, model_type: AIModelType, analysis_type: str):
        """获取缓存的分析结果"""
        if not self.cache_enabled:
            return None
        
        cache_key = self.get_cache_key(symbol, model_type, analysis_type)
        if cache_key in self.analysis_cache:
            timestamp, result = self.analysis_cache[cache_key]
            if (datetime.now() - timestamp).total_seconds() < self.cache_ttl:
                return result
        return None
    
    def set_cached_analysis(self, symbol: str, model_type: AIModelType, analysis_type: str, result):
        """设置缓存分析结果"""
        if not self.cache_enabled:
            return
        
        cache_key = self.get_cache_key(symbol, model_type, analysis_type)
        self.analysis_cache[cache_key] = (datetime.now(), result)
    
    async def analyze_stock(self, symbol: str, market_data: Dict, financial_data: Dict, 
                           news_data: List, technical_data: Dict) -> Dict[AIModelType, AIAnalysisResult]:
        """分析股票 - 四大模型并行分析"""
        analysis_results = {}
        
        # 准备分析数据
        analysis_context = self.prepare_analysis_context(symbol, market_data, financial_data, news_data, technical_data)
        
        # 并行调用四大模型
        tasks = []
        for model_type in self.models.keys():
            task = self.analyze_with_model(model_type, symbol, analysis_context)
            tasks.append(task)
        
        # 等待所有分析完成
        for task in tasks:
            try:
                model_type, result = await task
                if result:
                    analysis_results[model_type] = result
            except Exception as e:
                print(f"模型 {model_type.value} 分析失败: {e}")
        
        return analysis_results
    
    def prepare_analysis_context(self, symbol: str, market_data: Dict, financial_data: Dict, 
                               news_data: List, technical_data: Dict) -> Dict:
        """准备分析上下文数据"""
        return {
            "symbol": symbol,
            "market_data": market_data,
            "financial_data": financial_data,
            "news_data": news_data[:10],  # 取最近10条新闻
            "technical_data": technical_data,
            "analysis_timestamp": datetime.now().isoformat(),
            "market_conditions": self.get_market_conditions()
        }
    
    def get_market_conditions(self) -> Dict:
        """获取市场整体状况"""
        # 模拟市场状况分析
        return {
            "market_trend": np.random.choice(["上涨", "震荡", "下跌"]),
            "market_sentiment": np.random.choice(["乐观", "中性", "悲观"]),
            "risk_appetite": np.random.choice(["高风险", "中风险", "低风险"]),
            "sector_rotation": np.random.choice(["科技", "消费", "金融", "医药", "周期"])
        }
    
    async def analyze_with_model(self, model_type: AIModelType, symbol: str, context: Dict) -> Tuple[AIModelType, Optional[AIAnalysisResult]]:
        """使用指定模型分析股票"""
        try:
            # 检查缓存
            cached_result = self.get_cached_analysis(symbol, model_type, "stock_analysis")
            if cached_result:
                return model_type, cached_result
            
            # 模拟AI分析 - 实际应用中替换为真实API调用
            analysis_result = self.simulate_ai_analysis(model_type, symbol, context)
            
            # 缓存结果
            self.set_cached_analysis(symbol, model_type, "stock_analysis", analysis_result)
            
            return model_type, analysis_result
            
        except Exception as e:
            print(f"模型 {model_type.value} 分析股票 {symbol} 失败: {e}")
            return model_type, None
    
    def simulate_ai_analysis(self, model_type: AIModelType, symbol: str, context: Dict) -> AIAnalysisResult:
        """模拟AI分析结果"""
        # 基于模型类型生成不同的分析风格
        model_characteristics = {
            AIModelType.DEEPSEEK: {"aggressive": 0.7, "technical_focus": 0.8},
            AIModelType.QWEN: {"aggressive": 0.5, "technical_focus": 0.6},
            AIModelType.CHATGPT: {"aggressive": 0.6, "technical_focus": 0.7},
            AIModelType.GEMINI: {"aggressive": 0.4, "technical_focus": 0.5}
        }
        
        chars = model_characteristics.get(model_type, {"aggressive": 0.5, "technical_focus": 0.6})
        
        # 生成推荐和置信度
        base_score = np.random.uniform(0.5, 0.9)
        confidence = base_score * 0.8 + 0.2  # 置信度在0.6-0.92之间
        
        # 根据模型特性调整推荐
        if chars["aggressive"] > 0.6:
            # 激进型模型更倾向于买入推荐
            if base_score > 0.7:
                recommendation = "强力买入"
            elif base_score > 0.5:
                recommendation = "买入"
            else:
                recommendation = "持有"
        else:
            # 保守型模型更谨慎
            if base_score > 0.8:
                recommendation = "强力买入"
            elif base_score > 0.65:
                recommendation = "买入"
            elif base_score > 0.4:
                recommendation = "持有"
            else:
                recommendation = "减持"
        
        # 计算目标价格和止损价
        current_price = context["market_data"].get("current_price", 10.0)
        price_multiplier = 1.0 + (base_score - 0.5) * 0.3  # -15% 到 +15%
        target_price = current_price * price_multiplier
        stop_loss = current_price * (1 - np.random.uniform(0.05, 0.15))
        
        # 生成分析理由
        reasoning = self.generate_analysis_reasoning(model_type, symbol, recommendation, context)
        
        # 技术指标分析
        technical_indicators = self.analyze_technical_indicators(context["technical_data"])
        
        # 基本面分析
        fundamental_analysis = self.analyze_fundamentals(context["financial_data"])
        
        # 情感分析
        sentiment_analysis = self.analyze_sentiment(context["news_data"])
        
        return AIAnalysisResult(
            symbol=symbol,
            model_type=model_type,
            recommendation=recommendation,
            confidence=confidence,
            target_price=round(target_price, 2),
            stop_loss=round(stop_loss, 2),
            reasoning=reasoning,
            risk_level=self.assess_risk_level(base_score),
            position_suggestion=np.random.uniform(5, 20),
            holding_period=np.random.randint(30, 180),
            expected_return=round((target_price - current_price) / current_price, 3),
            technical_indicators=technical_indicators,
            fundamental_analysis=fundamental_analysis,
            sentiment_analysis=sentiment_analysis,
            timestamp=datetime.now()
        )
    
    def generate_analysis_reasoning(self, model_type: AIModelType, symbol: str, recommendation: str, context: Dict) -> str:
        """生成分析理由"""
        model_names = {
            AIModelType.DEEPSEEK: "DeepSeek",
            AIModelType.QWEN: "通义千问",
            AIModelType.CHATGPT: "ChatGPT",
            AIModelType.GEMINI: "Gemini"
        }
        
        model_name = model_names[model_type]
        
        reasoning_templates = {
            "强力买入": [
                f"基于{model_name}的深度分析，{symbol}当前处于强势上涨通道，技术面多项指标呈现买入信号，基本面稳健，建议积极配置。",
                f"{model_name}分析认为{symbol}具备强劲的增长动力，技术形态突破关键阻力位，资金面持续流入，建议重仓参与。"
            ],
            "买入": [
                f"{model_name}评估{symbol}具备较好的投资价值，技术面支撑较强，基本面符合预期，建议适度配置。",
                f"根据{model_name}的分析，{symbol}当前估值合理，成长性明确，技术指标显示上升趋势，建议买入持有。"
            ],
            "持有": [
                f"{model_name}认为{symbol}目前处于震荡整理阶段，建议持有观望，等待明确方向信号。",
                f"基于{model_name}的分析，{symbol}短期缺乏明确催化剂，但中长期前景依然看好，建议耐心持有。"
            ],
            "减持": [
                f"{model_name}检测到{symbol}技术面出现疲软信号，建议逐步减持控制风险。",
                f"根据{model_name}的风险评估，{symbol}面临一定的调整压力，建议降低仓位等待更好时机。"
            ],
            "卖出": [
                f"{model_name}强烈建议卖出{symbol}，技术面破位下行，基本面出现恶化迹象。",
                f"基于{model_name}的紧急预警，{symbol}风险显著上升，建议立即卖出规避风险。"
            ]
        }
        
        template = np.random.choice(reasoning_templates.get(recommendation, ["建议继续观察。"]))
        return template
    
    def analyze_technical_indicators(self, technical_data: Dict) -> Dict:
        """分析技术指标"""
        if not technical_data:
            return {}
        
        rsi = technical_data.get('rsi', 50)
        macd = technical_data.get('macd', 0)
        macd_histogram = technical_data.get('macd_histogram', 0)
        kdj_k = technical_data.get('kdj_k', 50)
        
        # 技术面评分
        technical_score = 0
        
        # RSI分析
        if 30 < rsi < 70:
            technical_score += 0.3
        elif 20 < rsi <= 30 or 70 <= rsi < 80:
            technical_score += 0.15
        else:
            technical_score += 0
        
        # MACD分析
        if macd_histogram > 0:
            technical_score += 0.4
        elif macd_histogram == 0:
            technical_score += 0.2
        else:
            technical_score += 0
        
        # KDJ分析
        if kdj_k > 20 and kdj_k < 80:
            technical_score += 0.3
        else:
            technical_score += 0.1
        
        return {
            "rsi": rsi,
            "rsi_signal": "超买" if rsi > 70 else "超卖" if rsi < 30 else "中性",
            "macd": macd,
            "macd_signal": "金叉" if macd_histogram > 0 else "死叉",
            "kdj": kdj_k,
            "kdj_signal": "超买" if kdj_k > 80 else "超卖" if kdj_k < 20 else "中性",
            "technical_score": round(technical_score, 3),
            "trend": "上升" if technical_score > 0.6 else "下降" if technical_score < 0.4 else "震荡"
        }
    
    def analyze_fundamentals(self, financial_data: Dict) -> Dict:
        """分析基本面"""
        if not financial_data:
            return {}
        
        pe_ratio = financial_data.get('pe_ratio', 15)
        pb_ratio = financial_data.get('pb_ratio', 2.0)
        eps = financial_data.get('eps', 1.0)
        revenue_growth = financial_data.get('revenue_growth', 0.1)
        
        # 基本面评分
        fundamental_score = 0
        
        # PE估值分析
        if 8 <= pe_ratio <= 20:
            fundamental_score += 0.4
        elif 20 < pe_ratio <= 30:
            fundamental_score += 0.2
        else:
            fundamental_score += 0
        
        # PB估值分析
        if pb_ratio <= 3:
            fundamental_score += 0.3
        elif 3 < pb_ratio <= 5:
            fundamental_score += 0.15
        else:
            fundamental_score += 0
        
        # 成长性分析
        if revenue_growth > 0.15:
            fundamental_score += 0.3
        elif revenue_growth > 0:
            fundamental_score += 0.15
        else:
            fundamental_score += 0
        
        return {
            "pe_ratio": pe_ratio,
            "pb_ratio": pb_ratio,
            "eps": eps,
            "revenue_growth": revenue_growth,
            "fundamental_score": round(fundamental_score, 3),
            "valuation": "低估" if fundamental_score > 0.7 else "高估" if fundamental_score < 0.4 else "合理"
        }
    
    def analyze_sentiment(self, news_data: List) -> Dict:
        """分析市场情绪"""
        if not news_data:
            return {}
        
        sentiment_scores = [news.get('sentiment_score', 0) for news in news_data]
        avg_sentiment = np.mean(sentiment_scores) if sentiment_scores else 0
        
        # 情绪评分
        sentiment_score = (avg_sentiment + 1) / 2  # 从[-1,1]映射到[0,1]
        
        return {
            "sentiment_score": round(sentiment_score, 3),
            "sentiment": "积极" if sentiment_score > 0.6 else "消极" if sentiment_score < 0.4 else "中性",
            "news_count": len(news_data),
            "avg_sentiment": round(avg_sentiment, 3)
        }
    
    def assess_risk_level(self, score: float) -> str:
        """评估风险等级"""
        if score > 0.8:
            return "低"
        elif score > 0.6:
            return "中低"
        elif score > 0.4:
            return "中"
        elif score > 0.2:
            return "中高"
        else:
            return "高"
    
    def generate_stock_recommendations(self, symbols: List[str], market_data: Dict, 
                                     financial_data: Dict, news_data: Dict, 
                                     technical_data: Dict) -> List[StockRecommendation]:
        """生成股票推荐列表"""
        recommendations = []
        
        for symbol in symbols:
            try:
                # 获取四大模型分析结果
                analysis_context = self.prepare_analysis_context(symbol, market_data, financial_data, news_data.get(symbol, []), technical_data.get(symbol, {}))
                
                # 模拟四大模型分析
                model_results = {}
                for model_type in [AIModelType.DEEPSEEK, AIModelType.QWEN, AIModelType.CHATGPT, AIModelType.GEMINI]:
                    if model_type in self.models:
                        result = self.simulate_ai_analysis(model_type, symbol, analysis_context)
                        model_results[model_type] = result
                
                # 计算综合评分
                total_score, technical_score, fundamental_score, sentiment_score = self.calculate_comprehensive_score(model_results, analysis_context)
                
                # 生成推荐
                recommendation = self.generate_comprehensive_recommendation(total_score, model_results)
                
                # 创建推荐对象
                stock_recommendation = StockRecommendation(
                    symbol=symbol,
                    name=self.get_stock_name(symbol),
                    total_score=total_score,
                    technical_score=technical_score,
                    fundamental_score=fundamental_score,
                    sentiment_score=sentiment_score,
                    recommendation=recommendation,
                    confidence=total_score,
                    current_price=market_data.get(symbol, {}).get('current_price', 0),
                    change_rate=market_data.get(symbol, {}).get('change_rate', 0),
                    ai_models_consensus=self.get_models_consensus(model_results)
                )
                
                recommendations.append(stock_recommendation)
                
            except Exception as e:
                print(f"生成股票 {symbol} 推荐失败: {e}")
                continue
        
        # 按总分排序
        recommendations.sort(key=lambda x: x.total_score, reverse=True)
        
        return recommendations
    
    def calculate_comprehensive_score(self, model_results: Dict, context: Dict) -> Tuple[float, float, float, float]:
        """计算综合评分"""
        if not model_results:
            return 0.5, 0.5, 0.5, 0.5
        
        # 各模型置信度加权平均
        total_scores = []
        technical_scores = []
        fundamental_scores = []
        sentiment_scores = []
        
        for result in model_results.values():
            # 使用置信度作为权重
            weight = result.confidence
            
            # 技术面评分
            tech_score = result.technical_indicators.get('technical_score', 0.5)
            technical_scores.append(tech_score * weight)
            
            # 基本面评分
            fund_score = result.fundamental_analysis.get('fundamental_score', 0.5)
            fundamental_scores.append(fund_score * weight)
            
            # 情感面评分
            sent_score = result.sentiment_analysis.get('sentiment_score', 0.5)
            sentiment_scores.append(sent_score * weight)
            
            # 综合评分（考虑推荐方向）
            rec_weight = self.recommendation_to_weight(result.recommendation)
            model_total_score = (tech_score * 0.4 + fund_score * 0.3 + sent_score * 0.3) * rec_weight
            total_scores.append(model_total_score * weight)
        
        # 计算加权平均
        total_weights = sum(result.confidence for result in model_results.values())
        
        if total_weights > 0:
            total_score = sum(total_scores) / total_weights
            technical_score = sum(technical_scores) / total_weights
            fundamental_score = sum(fundamental_scores) / total_weights
            sentiment_score = sum(sentiment_scores) / total_weights
        else:
            total_score = technical_score = fundamental_score = sentiment_score = 0.5
        
        return (
            min(max(total_score, 0), 1),
            min(max(technical_score, 0), 1),
            min(max(fundamental_score, 0), 1),
            min(max(sentiment_score, 0), 1)
        )
    
    def recommendation_to_weight(self, recommendation: str) -> float:
        """将推荐转换为权重"""
        weight_map = {
            "强力买入": 1.2,
            "买入": 1.0,
            "持有": 0.8,
            "减持": 0.5,
            "卖出": 0.2
        }
        return weight_map.get(recommendation, 0.8)
    
    def generate_comprehensive_recommendation(self, total_score: float, model_results: Dict) -> str:
        """生成综合推荐"""
        # 统计各模型推荐
        rec_counts = {}
        for result in model_results.values():
            rec = result.recommendation
            rec_counts[rec] = rec_counts.get(rec, 0) + 1
        
        # 找到最多的推荐
        if rec_counts:
            max_rec = max(rec_counts, key=rec_counts.get)
            max_count = rec_counts[max_rec]
            
            # 如果多数模型一致，使用该推荐
            if max_count >= 2:  # 至少2个模型一致
                return max_rec
        
        # 否则基于总分决定
        if total_score > 0.8:
            return "强力买入"
        elif total_score > 0.7:
            return "买入"
        elif total_score > 0.5:
            return "持有"
        elif total_score > 0.3:
            return "减持"
        else:
            return "卖出"
    
    def get_models_consensus(self, model_results: Dict) -> Dict:
        """获取模型共识"""
        rec_counts = {}
        for result in model_results.values():
            rec = result.recommendation
            rec_counts[rec] = rec_counts.get(rec, 0) + 1
        
        return {
            "total_models": len(model_results),
            "recommendation_counts": rec_counts,
            "consensus": max(rec_counts, key=rec_counts.get) if rec_counts else "持有"
        }
    
    def get_stock_name(self, symbol: str) -> str:
        """获取股票名称"""
        name_map = {
            '000001': '平安银行', '600036': '招商银行', '300750': '宁德时代',
            '000858': '五粮液', '601318': '中国平安', '600519': '贵州茅台',
            '000002': '万科A', '600276': '恒瑞医药', '601888': '中国中免',
            '002415': '海康威视', '300059': '东方财富', '601012': '隆基绿能'
        }
        return name_map.get(symbol, f"股票{symbol}")
    
    def generate_market_report(self, market_analysis: Dict) -> str:
        """生成市场分析报告"""
        # 模拟生成市场报告
        report_templates = [
            "基于四大AI模型的综合分析，当前市场整体呈现{trend}趋势。技术面显示{support_resistance}，建议{strategy}。",
            "市场情绪分析表明当前投资者情绪为{sentiment}，资金流向显示{flow_direction}，建议关注{sectors}板块。",
            "综合技术指标和基本面数据，市场短期可能{short_term}，中长期{long_term}，建议{advice}。"
        ]
        
        template = np.random.choice(report_templates)
        
        return template.format(
            trend=market_analysis.get('trend', '震荡'),
            support_resistance=market_analysis.get('support_resistance', '关键支撑位附近'),
            strategy=market_analysis.get('strategy', '谨慎操作'),
            sentiment=market_analysis.get('sentiment', '中性'),
            flow_direction=market_analysis.get('flow_direction', '均衡'),
            sectors=market_analysis.get('sectors', '科技'),
            short_term=market_analysis.get('short_term', '震荡整理'),
            long_term=market_analysis.get('long_term', '谨慎乐观'),
            advice=market_analysis.get('advice', '控制仓位')
        )
    
    def detect_anomalies(self, market_data: Dict, threshold: float = 2.0) -> List[Dict]:
        """检测市场异常"""
        anomalies = []
        
        for symbol, data in market_data.items():
            try:
                price = data.get('current_price', 0)
                volume = data.get('volume', 0)
                change_rate = data.get('change_rate', 0)
                
                # 检测价格异常波动
                if abs(change_rate) > threshold:
                    anomalies.append({
                        'symbol': symbol,
                        'type': 'price_anomaly',
                        'severity': 'high' if abs(change_rate) > 5 else 'medium',
                        'description': f"{symbol} 价格异常波动: {change_rate:.2f}%",
                        'timestamp': datetime.now()
                    })
                
                # 检测成交量异常
                avg_volume = self.get_average_volume(symbol)
                if volume > avg_volume * 3:
                    anomalies.append({
                        'symbol': symbol,
                        'type': 'volume_anomaly',
                        'severity': 'medium',
                        'description': f"{symbol} 成交量异常放大",
                        'timestamp': datetime.now()
                    })
                    
            except Exception as e:
                print(f"检测{symbol}异常失败: {e}")
        
        return anomalies
    
    def get_average_volume(self, symbol: str) -> float:
        """获取平均成交量（模拟）"""
        volume_map = {
            '000001': 5000000, '600036': 3000000, '300750': 2000000,
            '000858': 1500000, '601318': 2500000, '600519': 800000
        }
        return volume_map.get(symbol, 1000000)
    
    def answer_question(self, question: str, context: Dict) -> str:
        """回答用户问题"""
        # 简单的问答系统
        question_lower = question.lower()
        
        if any(word in question_lower for word in ['推荐', '买什么', '选股']):
            return "基于当前市场分析，建议关注科技和新能源板块的龙头股，具体推荐请查看智能选股页面。"
        
        elif any(word in question_lower for word in ['行情', '走势', '趋势']):
            return "当前市场整体呈现震荡上行趋势，建议关注技术面突破的个股。"
        
        elif any(word in question_lower for word in ['风险', '危险', '下跌']):
            return "检测到部分个股存在调整风险，建议控制仓位，设置止损。"
        
        elif any(word in question_lower for word in ['策略', '操作', '交易']):
            return "建议采用趋势跟踪策略，结合基本面选股，严格风险控制。"
        
        else:
            return "这个问题需要更详细的分析，建议查看具体的股票分析报告或联系投资顾问。"