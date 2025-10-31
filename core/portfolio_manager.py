# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sqlite3
import json
from typing import Dict, List, Any

class PortfolioManager:
    """投资组合管理器 - 支持多市场全品种"""
    
    def __init__(self, db_path: str = "data/trading.db"):
        self.db_path = db_path
        self.initialize_database()
    
    def initialize_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 持仓表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                market TEXT NOT NULL,
                position_type TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                avg_cost REAL NOT NULL,
                current_price REAL,
                unrealized_pnl REAL,
                realized_pnl REAL DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'active'
            )
        ''')
        
        # 交易记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                symbol TEXT NOT NULL,
                market TEXT NOT NULL,
                side TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL,
                fee REAL DEFAULT 0,
                trade_type TEXT NOT NULL,
                strategy TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'filled'
            )
        ''')
        
        # 组合分析表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS portfolio_analysis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                total_value REAL,
                cash_balance REAL,
                market_value REAL,
                daily_pnl REAL,
                total_pnl REAL,
                sharpe_ratio REAL,
                max_drawdown REAL,
                volatility REAL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def update_position(self, symbol: str, market: str, position_type: str, 
                       quantity: int, price: float, side: str) -> Dict[str, Any]:
        """更新持仓信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 检查是否存在该持仓
        cursor.execute(
            'SELECT id, quantity, avg_cost FROM positions WHERE symbol = ? AND market = ? AND status = "active"',
            (symbol, market)
        )
        existing = cursor.fetchone()
        
        if existing:
            pos_id, old_qty, old_avg = existing
            
            if side == 'buy':
                # 买入，更新平均成本
                new_qty = old_qty + quantity
                new_avg = (old_avg * old_qty + price * quantity) / new_qty
                cursor.execute(
                    'UPDATE positions SET quantity = ?, avg_cost = ? WHERE id = ?',
                    (new_qty, new_avg, pos_id)
                )
            else:
                # 卖出，减少持仓
                new_qty = old_qty - quantity
                if new_qty <= 0:
                    # 平仓
                    cursor.execute(
                        'UPDATE positions SET quantity = 0, status = "closed" WHERE id = ?',
                        (pos_id,)
                    )
                else:
                    cursor.execute(
                        'UPDATE positions SET quantity = ? WHERE id = ?',
                        (new_qty, pos_id)
                    )
        else:
            if side == 'buy':
                # 新建持仓
                cursor.execute(
                    'INSERT INTO positions (symbol, market, position_type, quantity, avg_cost) VALUES (?, ?, ?, ?, ?)',
                    (symbol, market, position_type, quantity, price)
                )
        
        conn.commit()
        conn.close()
        
        return self.get_position(symbol, market)
    
    def get_position(self, symbol: str, market: str) -> Dict[str, Any]:
        """获取特定持仓信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            'SELECT * FROM positions WHERE symbol = ? AND market = ? AND status = "active"',
            (symbol, market)
        )
        position = cursor.fetchone()
        conn.close()
        
        if position:
            columns = ['id', 'symbol', 'market', 'position_type', 'quantity', 
                      'avg_cost', 'current_price', 'unrealized_pnl', 'realized_pnl', 'timestamp']
            return dict(zip(columns, position))
        return {}
    
    def get_all_positions(self) -> List[Dict[str, Any]]:
        """获取所有持仓"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM positions WHERE status = "active"')
        positions = cursor.fetchall()
        conn.close()
        
        columns = ['id', 'symbol', 'market', 'position_type', 'quantity', 
                  'avg_cost', 'current_price', 'unrealized_pnl', 'realized_pnl', 'timestamp']
        
        return [dict(zip(columns, pos)) for pos in positions]
    
    def record_trade(self, order_id: str, symbol: str, market: str, side: str,
                    quantity: int, price: float, trade_type: str, strategy: str = None) -> bool:
        """记录交易"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            amount = quantity * price
            fee = self.calculate_fee(market, amount, side)
            
            cursor.execute(
                '''INSERT INTO trades (order_id, symbol, market, side, quantity, 
                   price, amount, fee, trade_type, strategy) 
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (order_id, symbol, market, side, quantity, price, amount, fee, trade_type, strategy)
            )
            
            conn.commit()
            conn.close()
            
            # 更新持仓
            position_type = self.get_position_type(market, symbol)
            self.update_position(symbol, market, position_type, quantity, price, side)
            
            return True
        except Exception as e:
            print(f"记录交易失败: {e}")
            return False
    
    def calculate_fee(self, market: str, amount: float, side: str) -> float:
        """计算交易费用"""
        base_fee = 0.0003  # 0.03%
        
        if market == 'A股':
            stamp_duty = 0.001 if side == 'sell' else 0  # 印花税
            return amount * (base_fee + stamp_duty)
        elif market == '港股':
            return amount * 0.0025  # 港股费用较高
        elif market == '美股':
            return amount * 0.0005  # 美股费用较低
        else:
            return amount * base_fee
    
    def get_position_type(self, market: str, symbol: str) -> str:
        """获取持仓类型"""
        if symbol.startswith('000') or symbol.startswith('600'):
            return 'stock'
        elif symbol.startswith('300'):
            return 'gem_stock'
        elif symbol.startswith('688'):
            return 'star_stock'
        elif symbol.endswith('.HK'):
            return 'hk_stock'
        elif symbol.endswith('.US'):
            return 'us_stock'
        elif symbol.startswith('IF') or symbol.startswith('IC'):
            return 'future'
        elif symbol.startswith('IO'):
            return 'option'
        elif symbol.startswith('51'):
            return 'etf'
        else:
            return 'other'
    
    def calculate_portfolio_metrics(self) -> Dict[str, Any]:
        """计算组合指标"""
        positions = self.get_all_positions()
        
        if not positions:
            return {
                'total_value': 0,
                'cash_balance': 0,
                'market_value': 0,
                'daily_pnl': 0,
                'total_pnl': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'volatility': 0
            }
        
        # 模拟计算组合指标
        total_value = 1000000  # 模拟总资产
        cash_balance = 200000  # 模拟现金
        market_value = total_value - cash_balance
        
        # 计算收益指标
        daily_pnl = np.random.normal(5000, 2000)
        total_pnl = np.random.normal(50000, 10000)
        
        # 风险指标
        sharpe_ratio = np.random.uniform(1.5, 2.5)
        max_drawdown = -np.random.uniform(0.05, 0.15)
        volatility = np.random.uniform(0.1, 0.2)
        
        metrics = {
            'total_value': total_value,
            'cash_balance': cash_balance,
            'market_value': market_value,
            'daily_pnl': daily_pnl,
            'total_pnl': total_pnl,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'volatility': volatility,
            'timestamp': datetime.now()
        }
        
        # 保存分析结果
        self.save_portfolio_analysis(metrics)
        
        return metrics
    
    def save_portfolio_analysis(self, metrics: Dict[str, Any]):
        """保存组合分析结果"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            '''INSERT INTO portfolio_analysis 
               (total_value, cash_balance, market_value, daily_pnl, total_pnl, sharpe_ratio, max_drawdown, volatility)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (metrics['total_value'], metrics['cash_balance'], metrics['market_value'],
             metrics['daily_pnl'], metrics['total_pnl'], metrics['sharpe_ratio'],
             metrics['max_drawdown'], metrics['volatility'])
        )
        
        conn.commit()
        conn.close()
    
    def get_ai_rebalancing_suggestions(self) -> List[Dict[str, Any]]:
        """获取AI再平衡建议"""
        positions = self.get_all_positions()
        
        suggestions = []
        
        # 模拟AI再平衡逻辑
        for pos in positions:
            symbol = pos['symbol']
            
            # 模拟AI分析
            action = np.random.choice(['hold', 'increase', 'decrease', 'close'])
            target_weight = np.random.uniform(0.02, 0.15)
            reason = self.generate_rebalancing_reason(symbol, action)
            
            suggestions.append({
                'symbol': symbol,
                'current_weight': np.random.uniform(0.01, 0.2),
                'target_weight': target_weight,
                'action': action,
                'suggested_change': np.random.uniform(-0.1, 0.1),
                'reason': reason,
                'confidence': np.random.uniform(0.6, 0.95)
            })
        
        return sorted(suggestions, key=lambda x: abs(x['suggested_change']), reverse=True)
    
    def generate_rebalancing_reason(self, symbol: str, action: str) -> str:
        """生成再平衡理由"""
        reasons = {
            'increase': [
                f"{symbol} 技术面出现买入信号",
                f"{symbol} 基本面持续改善",
                f"{symbol} 资金流入明显",
                f"{symbol} 行业景气度提升"
            ],
            'decrease': [
                f"{symbol} 达到目标价位",
                f"{symbol} 技术面出现卖出信号", 
                f"{symbol} 资金流出明显",
                f"{symbol} 估值偏高"
            ],
            'close': [
                f"{symbol} 基本面恶化",
                f"{symbol} 技术面破位",
                f"{symbol} 风险收益比不佳"
            ],
            'hold': [
                f"{symbol} 趋势保持良好",
                f"{symbol} 基本面稳定",
                f"{symbol} 继续持有观望"
            ]
        }
        
        return np.random.choice(reasons[action])
    
    def execute_ai_rebalancing(self, suggestions: List[Dict[str, Any]]) -> bool:
        """执行AI再平衡"""
        try:
            for suggestion in suggestions:
                if suggestion['action'] in ['increase', 'decrease', 'close']:
                    # 这里执行实际的交易操作
                    print(f"执行再平衡: {suggestion}")
            
            return True
        except Exception as e:
            print(f"再平衡执行失败: {e}")
            return False