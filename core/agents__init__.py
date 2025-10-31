from .technical_agent import TechnicalAnalysisAgent
from .fundamental_agent import FundamentalAnalysisAgent
from .sentiment_agent import SentimentAnalysisAgent
from .market_agent import MarketAnalysisAgent

class AgentOrchestrator:
    """智能体协调器 - 管理多个专业智能体"""
    
    def __init__(self):
        self.agents = {
            'technical': TechnicalAnalysisAgent(),
            'fundamental': FundamentalAnalysisAgent(),
            'sentiment': SentimentAnalysisAgent(),
            'market': MarketAnalysisAgent()
        }
        self.agent_weights = {
            'technical': 0.25,
            'fundamental': 0.25,
            'sentiment': 0.25,
            'market': 0.25
        }
    
    def get_consensus_decision(self, data, symbol, financial_data=None, news_data=None):
        """获取多智能体共识决策"""
        decisions = {}
        
        # 并行调用所有智能体
        for agent_name, agent in self.agents.items():
            try:
                if agent_name == 'technical':
                    decision = agent.analyze(data, symbol)
                elif agent_name == 'fundamental':
                    decision = agent.analyze(data, symbol, financial_data)
                elif agent_name == 'sentiment':
                    decision = agent.analyze(data, symbol, news_data)
                elif agent_name == 'market':
                    decision = agent.analyze(data, symbol)
                else:
                    decision = agent.analyze(data, symbol)
                
                decisions[agent_name] = decision
                print(f"🤖 {agent_name} 分析完成: {decision.get('signal', 'N/A')}")
                
            except Exception as e:
                print(f"智能体 {agent_name} 分析失败: {e}")
                decisions[agent_name] = {
                    'signal': 'HOLD',
                    'confidence': 0.5,
                    'reason': f'分析失败: {str(e)}',
                    'agent_type': agent_name
                }
        
        # 计算加权共识
        consensus_result = self._calculate_weighted_consensus(decisions)
        
        return consensus_result
    
    def _calculate_weighted_consensus(self, decisions: Dict) -> Dict:
        """计算加权共识"""
        total_weighted_signal = 0
        total_confidence = 0
        total_weight = 0
        
        agent_details = {}
        
        for agent_name, decision in decisions.items():
            if decision and isinstance(decision, dict):
                signal = decision.get('signal', 'HOLD')
                confidence = decision.get('confidence', 0.5)
                weight = self.agent_weights.get(agent_name, 0.25)
                
                # 将信号转换为数值
                signal_value = self._signal_to_value(signal)
                
                total_weighted_signal += signal_value * confidence * weight
                total_confidence += confidence * weight
                total_weight += weight
                
                # 保存智能体详情
                agent_details[agent_name] = {
                    'signal': signal,
                    'confidence': confidence,
                    'reason': decision.get('reason', '无理由'),
                    'details': decision  # 包含完整的分析详情
                }
        
        if total_weight > 0:
            consensus_score = total_weighted_signal / total_weight
            avg_confidence = total_confidence / total_weight
        else:
            consensus_score = 0
            avg_confidence = 0.5
        
        # 转换为交易信号
        if consensus_score > 0.3:
            final_signal = "BUY"
            final_confidence = min(0.95, 0.5 + consensus_score * 0.5)
        elif consensus_score < -0.3:
            final_signal = "SELL"
            final_confidence = min(0.95, 0.5 - consensus_score * 0.5)
        else:
            final_signal = "HOLD"
            final_confidence = 0.5
        
        # 生成共识理由
        consensus_reason = self._generate_consensus_reason(agent_details)
        
        return {
            'signal': final_signal,
            'confidence': round(final_confidence, 3),
            'consensus_score': round(consensus_score, 3),
            'reason': consensus_reason,
            'agent_details': agent_details,
            'total_agents': len(decisions),
            'active_agents': len([d for d in decisions.values() if d.get('signal') != 'HOLD'])
        }
    
    def _signal_to_value(self, signal: str) -> float:
        """将信号转换为数值"""
        signal_map = {
            "BUY": 1.0,
            "HOLD": 0.0,
            "SELL": -1.0
        }
        return signal_map.get(signal, 0.0)
    
    def _generate_consensus_reason(self, agent_details: Dict) -> str:
        """生成共识理由"""
        buy_agents = []
        sell_agents = []
        hold_agents = []
        
        for agent_name, details in agent_details.items():
            signal = details.get('signal', 'HOLD')
            if signal == 'BUY':
                buy_agents.append(agent_name)
            elif signal == 'SELL':
                sell_agents.append(agent_name)
            else:
                hold_agents.append(agent_name)
        
        if len(buy_agents) >= 3:
            return f"多数智能体({', '.join(buy_agents)})建议买入"
        elif len(sell_agents) >= 3:
            return f"多数智能体({', '.join(sell_agents)})建议卖出"
        elif len(buy_agents) > len(sell_agents):
            return f"买入智能体({len(buy_agents)})多于卖出智能体({len(sell_agents)})"
        elif len(sell_agents) > len(buy_agents):
            return f"卖出智能体({len(sell_agents)})多于买入智能体({len(buy_agents)})"
        else:
            return "智能体意见分歧，建议观望"
    
    def get_agent_performance(self) -> Dict:
        """获取智能体性能统计"""
        performance = {}
        for agent_name, agent in self.agents.items():
            performance[agent_name] = {
                'name': getattr(agent, 'name', agent_name),
                'methods': getattr(agent, 'analysis_methods', []),
                'weight': self.agent_weights.get(agent_name, 0.25)
            }
        return performance