import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime

class FundamentalAnalysisAgent:
    """基本面分析智能体"""
    
    def __init__(self):
        self.name = "Fundamental Analysis Agent"
        self.analysis_methods = [
            "valuation_analysis",
            "profitability_analysis", 
            "growth_analysis",
            "financial_health_analysis"
        ]
    
    def analyze(self, data, symbol, financial_data=None):
        """基本面分析"""
        try:
            if financial_data is None:
                financial_data = self._get_default_financial_data(symbol)
            
            analysis_results = {}
            
            # 估值分析
            valuation = self._valuation_analysis(financial_data)
            analysis_results['valuation'] = valuation
            
            # 盈利能力分析
            profitability = self._profitability_analysis(financial_data)
            analysis_results['profitability'] = profitability
            
            # 成长性分析
            growth = self._growth_analysis(financial_data)
            analysis_results['growth'] = growth
            
            # 财务健康度分析
            financial_health = self._financial_health_analysis(financial_data)
            analysis_results['financial_health'] = financial_health
            
            # 生成综合信号
            signal, confidence, reason = self._generate_fundamental_signal(analysis_results)
            
            return {
                'signal': signal,
                'confidence': confidence,
                'reason': reason,
                'analysis_details': analysis_results,
                'agent_type': 'fundamental'
            }
            
        except Exception as e:
            print(f"基本面分析失败: {e}")
            return {
                'signal': 'HOLD',
                'confidence': 0.5,
                'reason': f'基本面分析错误: {str(e)}',
                'agent_type': 'fundamental'
            }
    
    def _valuation_analysis(self, financial_data: Dict) -> Dict:
        """估值分析"""
        pe_ratio = financial_data.get('pe_ratio', 15)
        pb_ratio = financial_data.get('pb_ratio', 2.0)
        ps_ratio = financial_data.get('ps_ratio', 2.5)
        
        valuation_score = 0
        reasons = []
        
        # PE估值
        if pe_ratio < 10:
            valuation_score += 0.4
            reasons.append("PE估值较低")
        elif pe_ratio < 20:
            valuation_score += 0.2
            reasons.append("PE估值合理")
        else:
            valuation_score += 0
            reasons.append("PE估值较高")
        
        # PB估值
        if pb_ratio < 1:
            valuation_score += 0.3
            reasons.append("PB估值较低")
        elif pb_ratio < 2:
            valuation_score += 0.15
            reasons.append("PB估值合理")
        else:
            valuation_score += 0
            reasons.append("PB估值较高")
        
        # PS估值
        if ps_ratio < 1:
            valuation_score += 0.3
            reasons.append("PS估值较低")
        elif ps_ratio < 3:
            valuation_score += 0.15
            reasons.append("PS估值合理")
        else:
            valuation_score += 0
            reasons.append("PS估值较高")
        
        return {
            'score': round(valuation_score, 3),
            'pe_ratio': pe_ratio,
            'pb_ratio': pb_ratio,
            'ps_ratio': ps_ratio,
            'reasons': reasons,
            'rating': '低估' if valuation_score > 0.6 else '高估' if valuation_score < 0.3 else '合理'
        }
    
    def _profitability_analysis(self, financial_data: Dict) -> Dict:
        """盈利能力分析"""
        roe = financial_data.get('roe', 0.1)
        gross_margin = financial_data.get('gross_margin', 0.3)
        net_margin = financial_data.get('net_margin', 0.1)
        
        profitability_score = 0
        reasons = []
        
        # ROE分析
        if roe > 0.15:
            profitability_score += 0.4
            reasons.append("ROE较高")
        elif roe > 0.08:
            profitability_score += 0.2
            reasons.append("ROE一般")
        else:
            profitability_score += 0
            reasons.append("ROE较低")
        
        # 毛利率分析
        if gross_margin > 0.4:
            profitability_score += 0.3
            reasons.append("毛利率较高")
        elif gross_margin > 0.2:
            profitability_score += 0.15
            reasons.append("毛利率一般")
        else:
            profitability_score += 0
            reasons.append("毛利率较低")
        
        # 净利率分析
        if net_margin > 0.15:
            profitability_score += 0.3
            reasons.append("净利率较高")
        elif net_margin > 0.08:
            profitability_score += 0.15
            reasons.append("净利率一般")
        else:
            profitability_score += 0
            reasons.append("净利率较低")
        
        return {
            'score': round(profitability_score, 3),
            'roe': roe,
            'gross_margin': gross_margin,
            'net_margin': net_margin,
            'reasons': reasons,
            'rating': '优秀' if profitability_score > 0.6 else '较差' if profitability_score < 0.3 else '一般'
        }
    
    def _growth_analysis(self, financial_data: Dict) -> Dict:
        """成长性分析"""
        revenue_growth = financial_data.get('revenue_growth', 0.1)
        profit_growth = financial_data.get('profit_growth', 0.1)
        
        growth_score = 0
        reasons = []
        
        # 收入增长
        if revenue_growth > 0.2:
            growth_score += 0.5
            reasons.append("收入高速增长")
        elif revenue_growth > 0.1:
            growth_score += 0.3
            reasons.append("收入稳定增长")
        elif revenue_growth > 0:
            growth_score += 0.1
            reasons.append("收入微增")
        else:
            growth_score += 0
            reasons.append("收入下滑")
        
        # 利润增长
        if profit_growth > 0.2:
            growth_score += 0.5
            reasons.append("利润高速增长")
        elif profit_growth > 0.1:
            growth_score += 0.3
            reasons.append("利润稳定增长")
        elif profit_growth > 0:
            growth_score += 0.1
            reasons.append("利润微增")
        else:
            growth_score += 0
            reasons.append("利润下滑")
        
        return {
            'score': round(growth_score, 3),
            'revenue_growth': revenue_growth,
            'profit_growth': profit_growth,
            'reasons': reasons,
            'rating': '高成长' if growth_score > 0.6 else '低成长' if growth_score < 0.3 else '稳定成长'
        }
    
    def _financial_health_analysis(self, financial_data: Dict) -> Dict:
        """财务健康度分析"""
        debt_ratio = financial_data.get('debt_ratio', 0.5)
        current_ratio = financial_data.get('current_ratio', 1.5)
        cash_flow = financial_data.get('cash_flow', 0.1)
        
        health_score = 0
        reasons = []
        
        # 负债率
        if debt_ratio < 0.4:
            health_score += 0.4
            reasons.append("负债率较低")
        elif debt_ratio < 0.6:
            health_score += 0.2
            reasons.append("负债率合理")
        else:
            health_score += 0
            reasons.append("负债率较高")
        
        # 流动比率
        if current_ratio > 2:
            health_score += 0.3
            reasons.append("流动性充足")
        elif current_ratio > 1:
            health_score += 0.15
            reasons.append("流动性一般")
        else:
            health_score += 0
            reasons.append("流动性紧张")
        
        # 现金流
        if cash_flow > 0.15:
            health_score += 0.3
            reasons.append("现金流充沛")
        elif cash_flow > 0.05:
            health_score += 0.15
            reasons.append("现金流正常")
        else:
            health_score += 0
            reasons.append("现金流紧张")
        
        return {
            'score': round(health_score, 3),
            'debt_ratio': debt_ratio,
            'current_ratio': current_ratio,
            'cash_flow': cash_flow,
            'reasons': reasons,
            'rating': '健康' if health_score > 0.6 else '风险' if health_score < 0.3 else '一般'
        }
    
    def _generate_fundamental_signal(self, analysis_results: Dict) -> tuple:
        """生成基本面信号"""
        # 加权计算总分
        weights = {
            'valuation': 0.3,
            'profitability': 0.25,
            'growth': 0.25,
            'financial_health': 0.2
        }
        
        total_score = 0
        for key, result in analysis_results.items():
            total_score += result['score'] * weights.get(key, 0.25)
        
        # 生成信号
        if total_score > 0.7:
            signal = "BUY"
            confidence = min(0.9, 0.6 + total_score * 0.3)
            reason = "基本面优秀，强烈推荐"
        elif total_score > 0.5:
            signal = "BUY"
            confidence = 0.6 + (total_score - 0.5) * 2
            reason = "基本面良好，建议关注"
        elif total_score > 0.3:
            signal = "HOLD"
            confidence = 0.5
            reason = "基本面一般，谨慎持有"
        else:
            signal = "SELL"
            confidence = 0.6 + (0.3 - total_score) * 2
            reason = "基本面较差，建议减持"
        
        return signal, confidence, reason
    
    def _get_default_financial_data(self, symbol: str) -> Dict:
        """获取默认财务数据（模拟）"""
        # 在实际应用中，这里应该从数据库或API获取真实数据
        return {
            'pe_ratio': np.random.uniform(8, 25),
            'pb_ratio': np.random.uniform(0.8, 3.5),
            'ps_ratio': np.random.uniform(1, 5),
            'roe': np.random.uniform(0.05, 0.25),
            'gross_margin': np.random.uniform(0.2, 0.5),
            'net_margin': np.random.uniform(0.05, 0.2),
            'revenue_growth': np.random.uniform(-0.1, 0.3),
            'profit_growth': np.random.uniform(-0.1, 0.3),
            'debt_ratio': np.random.uniform(0.3, 0.7),
            'current_ratio': np.random.uniform(1, 3),
            'cash_flow': np.random.uniform(0.05, 0.2)
        }