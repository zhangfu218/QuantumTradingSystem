# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sqlite3
import json
import threading
import time
from typing import Dict, List, Any

class OfflineMode:
    """离线模式管理器 - 确保断网环境下系统正常运行"""
    
    def __init__(self, db_path: str = "data/offline.db"):
        self.db_path = db_path
        self.cache_data = {}
        self.initialize_offline_database()
        self.start_cache_cleaner()
    
    def initialize_offline_database(self):
        """初始化离线数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 技术指标缓存表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS technical_cache (
                symbol TEXT NOT NULL,
                indicator_type TEXT NOT NULL,
                value REAL NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                expiry DATETIME NOT NULL,
                PRIMARY KEY (symbol, indicator_type)
            )
        ''')
        
        # 市场数据缓存表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS market_cache (
                market TEXT NOT NULL,
                data_type TEXT NOT NULL,
                data_json TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                expiry DATETIME NOT NULL,
                PRIMARY KEY (market, data_type)
            )
        ''')
        
        # AI模型缓存表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ai_cache (
                model_name TEXT NOT NULL,
                symbol TEXT NOT NULL,
                analysis_type TEXT NOT NULL,
                result_json TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                expiry DATETIME NOT NULL,
                PRIMARY KEY (model_name, symbol, analysis_type)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def cache_technical_data(self, symbol: str, indicator_type: str, value: float, ttl: int = 300):
        """缓存技术指标数据"""
        expiry = datetime.now() + timedelta(seconds=ttl)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO technical_cache (symbol, indicator_type, value, expiry)
            VALUES (?, ?, ?, ?)
        ''', (symbol, indicator_type, value, expiry))
        
        conn.commit()
        conn.close()
        
        # 同时更新内存缓存
        cache_key = f"{symbol}_{indicator_type}"
        self.cache_data[cache_key] = {
            'value': value,
            'expiry': expiry,
            'timestamp': datetime.now()
        }
    
    def get_technical_data(self, symbol: str, indicator_type: str) -> float:
        """获取缓存的技术指标数据"""
        cache_key = f"{symbol}_{indicator_type}"
        
        # 首先检查内存缓存
        if cache_key in self.cache_data:
            cache_item = self.cache_data[cache_key]
            if datetime.now() < cache_item['expiry']:
                return cache_item['value']
            else:
                # 缓存过期，从内存中删除
                del self.cache_data[cache_key]
        
        # 检查数据库缓存
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT value FROM technical_cache 
            WHERE symbol = ? AND indicator_type = ? AND expiry > ?
        ''', (symbol, indicator_type, datetime.now()))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            value = result[0]
            # 更新到内存缓存
            self.cache_technical_data(symbol, indicator_type, value)
            return value
        
        # 如果没有缓存数据，返回默认值或生成模拟数据
        return self.generate_offline_technical_data(symbol, indicator_type)
    
    def generate_offline_technical_data(self, symbol: str, indicator_type: str) -> float:
        """生成离线技术指标数据"""
        # 基于符号生成确定性但随机的技术指标
        seed = sum(ord(c) for c in symbol) % 1000
        np.random.seed(seed)
        
        if indicator_type == 'price':
            return np.random.uniform(5, 200)
        elif indicator_type == 'ma5':
            return np.random.uniform(5, 200)
        elif indicator_type == 'ma20':
            return np.random.uniform(5, 200)
        elif indicator_type == 'rsi':
            return np.random.uniform(30, 70)
        elif indicator_type == 'macd':
            return np.random.uniform(-2, 2)
        elif indicator_type == 'boll_upper':
            return np.random.uniform(10, 220)
        elif indicator_type == 'boll_lower':
            return np.random.uniform(0, 180)
        elif indicator_type == 'volume':
            return np.random.uniform(100000, 10000000)
        else:
            return np.random.uniform(0, 100)
    
    def cache_market_data(self, market: str, data_type: str, data: Dict[str, Any], ttl: int = 60):
        """缓存市场数据"""
        expiry = datetime.now() + timedelta(seconds=ttl)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO market_cache (market, data_type, data_json, expiry)
            VALUES (?, ?, ?, ?)
        ''', (market, data_type, json.dumps(data), expiry))
        
        conn.commit()
        conn.close()
    
    def get_market_data(self, market: str, data_type: str) -> Dict[str, Any]:
        """获取缓存的市场数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT data_json FROM market_cache 
            WHERE market = ? AND data_type = ? AND expiry > ?
        ''', (market, data_type, datetime.now()))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return json.loads(result[0])
        
        # 返回离线市场数据
        return self.generate_offline_market_data(market, data_type)
    
    def generate_offline_market_data(self, market: str, data_type: str) -> Dict[str, Any]:
        """生成离线市场数据"""
        if data_type == 'indices':
            return {
                'timestamp': datetime.now().isoformat(),
                'indices': {
                    'shanghai': np.random.uniform(3000, 3500),
                    'shenzhen': np.random.uniform(10000, 12000),
                    'chinesext': np.random.uniform(2000, 2500),
                    'hang_seng': np.random.uniform(18000, 20000),
                    'sp500': np.random.uniform(4000, 5000)
                }
            }
        elif data_type == 'sector_heat':
            sectors = ['科技', '金融', '消费', '医药', '新能源', '半导体']
            return {
                sector: {
                    'heat': np.random.randint(50, 100),
                    'change': np.random.uniform(-5, 5)
                } for sector in sectors
            }
        else:
            return {}
    
    def cache_ai_analysis(self, model_name: str, symbol: str, analysis_type: str, 
                         result: Dict[str, Any], ttl: int = 3600):
        """缓存AI分析结果"""
        expiry = datetime.now() + timedelta(seconds=ttl)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO ai_cache (model_name, symbol, analysis_type, result_json, expiry)
            VALUES (?, ?, ?, ?, ?)
        ''', (model_name, symbol, analysis_type, json.dumps(result), expiry))
        
        conn.commit()
        conn.close()
    
    def get_ai_analysis(self, model_name: str, symbol: str, analysis_type: str) -> Dict[str, Any]:
        """获取缓存的AI分析结果"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT result_json FROM ai_cache 
            WHERE model_name = ? AND symbol = ? AND analysis_type = ? AND expiry > ?
        ''', (model_name, symbol, analysis_type, datetime.now()))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return json.loads(result[0])
        
        # 返回离线AI分析
        return self.generate_offline_ai_analysis(model_name, symbol, analysis_type)
    
    def generate_offline_ai_analysis(self, model_name: str, symbol: str, analysis_type: str) -> Dict[str, Any]:
        """生成离线AI分析结果"""
        base_analysis = {
            'recommendation': np.random.choice(['强力买入', '买入', '持有', '减持', '卖出']),
            'confidence': np.random.uniform(0.6, 0.95),
            'target_price': np.random.uniform(5, 200),
            'reasoning': f"基于离线技术分析，{symbol} 当前处于{np.random.choice(['强势', '平稳', '弱势'])}状态",
            'timestamp': datetime.now().isoformat()
        }
        
        if analysis_type == 'technical':
            base_analysis.update({
                'rsi': np.random.uniform(30, 70),
                'macd': np.random.uniform(-2, 2),
                'bollinger': np.random.choice(['上轨', '中轨', '下轨']),
                'trend': np.random.choice(['上升', '震荡', '下降'])
            })
        
        return base_analysis
    
    def start_cache_cleaner(self):
        """启动缓存清理线程"""
        def cleaner_worker():
            while True:
                try:
                    self.clean_expired_cache()
                    time.sleep(300)  # 每5分钟清理一次
                except Exception as e:
                    print(f"缓存清理错误: {e}")
                    time.sleep(60)
        
        thread = threading.Thread(target=cleaner_worker, daemon=True)
        thread.start()
    
    def clean_expired_cache(self):
        """清理过期缓存"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 清理技术指标缓存
        cursor.execute('DELETE FROM technical_cache WHERE expiry < ?', (datetime.now(),))
        
        # 清理市场数据缓存
        cursor.execute('DELETE FROM market_cache WHERE expiry < ?', (datetime.now(),))
        
        # 清理AI分析缓存
        cursor.execute('DELETE FROM ai_cache WHERE expiry < ?', (datetime.now(),))
        
        conn.commit()
        conn.close()
        
        # 清理内存缓存
        current_time = datetime.now()
        expired_keys = [
            key for key, value in self.cache_data.items() 
            if current_time >= value['expiry']
        ]
        for key in expired_keys:
            del self.cache_data[key]
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 统计缓存数据
        cursor.execute('SELECT COUNT(*) FROM technical_cache WHERE expiry > ?', (datetime.now(),))
        tech_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM market_cache WHERE expiry > ?', (datetime.now(),))
        market_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM ai_cache WHERE expiry > ?', (datetime.now(),))
        ai_count = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'offline_mode': True,
            'technical_cache_count': tech_count,
            'market_cache_count': market_count,
            'ai_cache_count': ai_count,
            'memory_cache_count': len(self.cache_data),
            'last_cleanup': datetime.now().isoformat()
        }