# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
import sqlite3
import requests
import time
import threading
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import pickle
import gzip

class DataManager:
    """数据管理器 - 负责实时数据获取、存储和离线模式管理"""
    
    def __init__(self, config_path="config/data_config.json"):
        self.config = self.load_config(config_path)
        self.offline_mode = False
        self.last_successful_connection = None
        self.connection_retry_count = 0
        self.max_retries = 5
        self.retry_delay = 60  # 秒
        
        # 初始化数据库
        self.db_path = "data/trading_data.db"
        self.init_database()
        
        # 启动数据更新线程
        self.start_data_update_thread()
    
    def load_config(self, config_path):
        """加载配置"""
        default_config = {
            "data_sources": {
                "market_data": "simulated",  # simulated, tushare, akshare, etc.
                "news_data": "simulated",
                "financial_data": "simulated"
            },
            "update_intervals": {
                "market_data": 60,  # 秒
                "news_data": 300,
                "financial_data": 3600
            },
            "storage_config": {
                "local_storage_limit_mb": 500,
                "cloud_sync": False,
                "data_retention_days": 30
            }
        }
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        except:
            print("使用默认数据配置")
        
        return default_config
    
    def init_database(self):
        """初始化数据库"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建市场数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS market_data (
                symbol TEXT,
                timestamp DATETIME,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume INTEGER,
                turnover REAL,
                PRIMARY KEY (symbol, timestamp)
            )
        ''')
        
        # 创建财务数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS financial_data (
                symbol TEXT,
                report_date DATE,
                revenue REAL,
                net_income REAL,
                eps REAL,
                pe_ratio REAL,
                pb_ratio REAL,
                PRIMARY KEY (symbol, report_date)
            )
        ''')
        
        # 创建新闻数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS news_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                title TEXT,
                content TEXT,
                sentiment_score REAL,
                relevance_score REAL,
                symbols TEXT
            )
        ''')
        
        # 创建技术指标表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS technical_indicators (
                symbol TEXT,
                timestamp DATETIME,
                rsi REAL,
                macd REAL,
                macd_signal REAL,
                macd_histogram REAL,
                kdj_k REAL,
                kdj_d REAL,
                kdj_j REAL,
                boll_upper REAL,
                boll_middle REAL,
                boll_lower REAL,
                PRIMARY KEY (symbol, timestamp)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def start_data_update_thread(self):
        """启动数据更新线程"""
        def update_worker():
            while True:
                try:
                    if not self.offline_mode:
                        self.update_all_data()
                        self.connection_retry_count = 0
                        self.last_successful_connection = datetime.now()
                    else:
                        # 离线模式下尝试重新连接
                        self.try_reconnect()
                    
                    time.sleep(self.config["update_intervals"]["market_data"])
                    
                except Exception as e:
                    print(f"数据更新线程错误: {e}")
                    self.offline_mode = True
                    time.sleep(30)
        
        thread = threading.Thread(target=update_worker, daemon=True)
        thread.start()
    
    def update_all_data(self):
        """更新所有数据"""
        try:
            # 更新市场数据
            self.update_market_data()
            
            # 更新财务数据
            self.update_financial_data()
            
            # 更新新闻数据
            self.update_news_data()
            
            # 更新技术指标
            self.update_technical_indicators()
            
            print(f"数据更新完成: {datetime.now()}")
            
        except Exception as e:
            print(f"数据更新失败: {e}")
            raise e
    
    def update_market_data(self):
        """更新市场数据"""
        try:
            # 模拟数据获取 - 实际应用中替换为真实数据源
            symbols = self.get_watchlist_symbols()
            market_data = []
            
            for symbol in symbols:
                data = self.get_symbol_market_data(symbol)
                if data:
                    market_data.append(data)
            
            # 保存到数据库
            self.save_market_data(market_data)
            
        except Exception as e:
            print(f"市场数据更新失败: {e}")
            raise e
    
    def get_symbol_market_data(self, symbol):
        """获取单个标的的市场数据"""
        try:
            # 模拟数据 - 替换为真实API调用
            base_price = self.get_base_price(symbol)
            volatility = self.get_volatility(symbol)
            
            # 生成随机价格波动
            change_percent = np.random.normal(0, volatility)
            current_price = base_price * (1 + change_percent / 100)
            
            return {
                'symbol': symbol,
                'timestamp': datetime.now(),
                'open': base_price,
                'high': max(base_price, current_price) * (1 + abs(np.random.normal(0, 0.01))),
                'low': min(base_price, current_price) * (1 - abs(np.random.normal(0, 0.01))),
                'close': current_price,
                'volume': np.random.randint(1000000, 10000000),
                'turnover': current_price * np.random.randint(1000000, 10000000)
            }
            
        except Exception as e:
            print(f"获取{symbol}市场数据失败: {e}")
            return None
    
    def get_base_price(self, symbol):
        """获取基础价格（模拟）"""
        price_map = {
            '000001': 13.25, '600036': 36.82, '300750': 185.60,
            '000858': 148.35, '601318': 48.36, '600519': 1685.42
        }
        return price_map.get(symbol, np.random.uniform(10, 200))
    
    def get_volatility(self, symbol):
        """获取波动率（模拟）"""
        volatility_map = {
            '000001': 1.5, '600036': 1.2, '300750': 3.5,
            '000858': 2.8, '601318': 1.8, '600519': 2.2
        }
        return volatility_map.get(symbol, 2.0)
    
    def get_watchlist_symbols(self):
        """获取监控标的列表"""
        return ['000001', '600036', '300750', '000858', '601318', '600519']
    
    def save_market_data(self, market_data):
        """保存市场数据到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for data in market_data:
            cursor.execute('''
                INSERT OR REPLACE INTO market_data 
                (symbol, timestamp, open, high, low, close, volume, turnover)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data['symbol'], data['timestamp'], data['open'], data['high'],
                data['low'], data['close'], data['volume'], data['turnover']
            ))
        
        conn.commit()
        conn.close()
    
    def update_financial_data(self):
        """更新财务数据"""
        try:
            symbols = self.get_watchlist_symbols()
            financial_data = []
            
            for symbol in symbols:
                data = self.get_symbol_financial_data(symbol)
                if data:
                    financial_data.append(data)
            
            self.save_financial_data(financial_data)
            
        except Exception as e:
            print(f"财务数据更新失败: {e}")
    
    def get_symbol_financial_data(self, symbol):
        """获取单个标的的财务数据"""
        try:
            return {
                'symbol': symbol,
                'report_date': datetime.now().date(),
                'revenue': np.random.uniform(1e9, 1e11),
                'net_income': np.random.uniform(1e8, 1e10),
                'eps': np.random.uniform(0.5, 5.0),
                'pe_ratio': np.random.uniform(8, 25),
                'pb_ratio': np.random.uniform(0.8, 3.5)
            }
        except Exception as e:
            print(f"获取{symbol}财务数据失败: {e}")
            return None
    
    def save_financial_data(self, financial_data):
        """保存财务数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for data in financial_data:
            cursor.execute('''
                INSERT OR REPLACE INTO financial_data 
                (symbol, report_date, revenue, net_income, eps, pe_ratio, pb_ratio)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                data['symbol'], data['report_date'], data['revenue'], 
                data['net_income'], data['eps'], data['pe_ratio'], data['pb_ratio']
            ))
        
        conn.commit()
        conn.close()
    
    def update_news_data(self):
        """更新新闻数据"""
        try:
            news_data = self.get_latest_news()
            self.save_news_data(news_data)
            
        except Exception as e:
            print(f"新闻数据更新失败: {e}")
    
    def get_latest_news(self):
        """获取最新新闻（模拟）"""
        news_templates = [
            "{}发布财报，业绩超预期",
            "{}获得机构增持评级",
            "{}行业政策利好频出",
            "{}技术突破引发市场关注",
            "{}外资持续流入",
            "{}重大项目签约"
        ]
        
        symbols = self.get_watchlist_symbols()
        news_data = []
        
        for _ in range(10):  # 生成10条模拟新闻
            symbol = np.random.choice(symbols)
            template = np.random.choice(news_templates)
            title = template.format(symbol)
            
            news_data.append({
                'timestamp': datetime.now(),
                'title': title,
                'content': f"{title}，详细内容...",
                'sentiment_score': np.random.uniform(-1, 1),
                'relevance_score': np.random.uniform(0.5, 1.0),
                'symbols': symbol
            })
        
        return news_data
    
    def save_news_data(self, news_data):
        """保存新闻数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for data in news_data:
            cursor.execute('''
                INSERT INTO news_data 
                (timestamp, title, content, sentiment_score, relevance_score, symbols)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                data['timestamp'], data['title'], data['content'],
                data['sentiment_score'], data['relevance_score'], data['symbols']
            ))
        
        conn.commit()
        conn.close()
    
    def update_technical_indicators(self):
        """更新技术指标"""
        try:
            symbols = self.get_watchlist_symbols()
            technical_data = []
            
            for symbol in symbols:
                data = self.calculate_technical_indicators(symbol)
                if data:
                    technical_data.append(data)
            
            self.save_technical_indicators(technical_data)
            
        except Exception as e:
            print(f"技术指标更新失败: {e}")
    
    def calculate_technical_indicators(self, symbol):
        """计算技术指标"""
        try:
            # 获取历史数据
            history_data = self.get_symbol_history(symbol, days=30)
            if not history_data:
                return None
            
            closes = [d['close'] for d in history_data]
            
            # 计算RSI
            rsi = self.calculate_rsi(closes)
            
            # 计算MACD
            macd, macd_signal, macd_histogram = self.calculate_macd(closes)
            
            # 计算KDJ
            kdj_k, kdj_d, kdj_j = self.calculate_kdj(history_data)
            
            # 计算布林带
            boll_upper, boll_middle, boll_lower = self.calculate_bollinger_bands(closes)
            
            return {
                'symbol': symbol,
                'timestamp': datetime.now(),
                'rsi': rsi,
                'macd': macd,
                'macd_signal': macd_signal,
                'macd_histogram': macd_histogram,
                'kdj_k': kdj_k,
                'kdj_d': kdj_d,
                'kdj_j': kdj_j,
                'boll_upper': boll_upper,
                'boll_middle': boll_middle,
                'boll_lower': boll_lower
            }
            
        except Exception as e:
            print(f"计算{symbol}技术指标失败: {e}")
            return None
    
    def calculate_rsi(self, closes, period=14):
        """计算RSI"""
        if len(closes) < period:
            return 50
        
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return round(rsi, 2)
    
    def calculate_macd(self, closes, fast=12, slow=26, signal=9):
        """计算MACD"""
        if len(closes) < slow:
            return 0, 0, 0
        
        ema_fast = self.ema(closes, fast)
        ema_slow = self.ema(closes, slow)
        macd = ema_fast - ema_slow
        macd_signal = self.ema([macd], signal)
        macd_histogram = macd - macd_signal
        
        return round(macd, 4), round(macd_signal, 4), round(macd_histogram, 4)
    
    def ema(self, data, period):
        """计算指数移动平均"""
        if len(data) == 0:
            return 0
        alpha = 2 / (period + 1)
        ema_value = data[0]
        for value in data[1:]:
            ema_value = alpha * value + (1 - alpha) * ema_value
        return ema_value
    
    def calculate_kdj(self, history_data, period=9):
        """计算KDJ"""
        if len(history_data) < period:
            return 50, 50, 50
        
        recent_data = history_data[-period:]
        current = recent_data[-1]
        
        high_prices = [d['high'] for d in recent_data]
        low_prices = [d['low'] for d in recent_data]
        
        highest_high = max(high_prices)
        lowest_low = min(low_prices)
        
        if highest_high == lowest_low:
            return 50, 50, 50
        
        rsv = ((current['close'] - lowest_low) / (highest_high - lowest_low)) * 100
        
        # 简化计算，实际需要更复杂的K,D,J计算
        k = 50 + (rsv - 50) * 0.3
        d = 50 + (k - 50) * 0.3
        j = 3 * k - 2 * d
        
        return round(k, 2), round(d, 2), round(j, 2)
    
    def calculate_bollinger_bands(self, closes, period=20, num_std=2):
        """计算布林带"""
        if len(closes) < period:
            return 0, 0, 0
        
        recent_closes = closes[-period:]
        middle = np.mean(recent_closes)
        std = np.std(recent_closes)
        
        upper = middle + num_std * std
        lower = middle - num_std * std
        
        return round(upper, 2), round(middle, 2), round(lower, 2)
    
    def get_symbol_history(self, symbol, days=30):
        """获取标的的历史数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        start_date = datetime.now() - timedelta(days=days)
        
        cursor.execute('''
            SELECT timestamp, open, high, low, close, volume 
            FROM market_data 
            WHERE symbol = ? AND timestamp >= ?
            ORDER BY timestamp
        ''', (symbol, start_date))
        
        rows = cursor.fetchall()
        conn.close()
        
        history_data = []
        for row in rows:
            history_data.append({
                'timestamp': row[0],
                'open': row[1],
                'high': row[2],
                'low': row[3],
                'close': row[4],
                'volume': row[5]
            })
        
        return history_data
    
    def save_technical_indicators(self, technical_data):
        """保存技术指标"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for data in technical_data:
            cursor.execute('''
                INSERT OR REPLACE INTO technical_indicators 
                (symbol, timestamp, rsi, macd, macd_signal, macd_histogram, 
                 kdj_k, kdj_d, kdj_j, boll_upper, boll_middle, boll_lower)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data['symbol'], data['timestamp'], data['rsi'], data['macd'],
                data['macd_signal'], data['macd_histogram'], data['kdj_k'],
                data['kdj_d'], data['kdj_j'], data['boll_upper'],
                data['boll_middle'], data['boll_lower']
            ))
        
        conn.commit()
        conn.close()
    
    def try_reconnect(self):
        """尝试重新连接"""
        if self.connection_retry_count >= self.max_retries:
            return False
        
        self.connection_retry_count += 1
        print(f"尝试重新连接 ({self.connection_retry_count}/{self.max_retries})")
        
        try:
            # 测试连接
            test_result = self.test_connection()
            if test_result:
                self.offline_mode = False
                self.connection_retry_count = 0
                print("重新连接成功")
                return True
            else:
                print("重新连接失败")
                return False
                
        except Exception as e:
            print(f"重新连接错误: {e}")
            return False
    
    def test_connection(self):
        """测试连接"""
        # 模拟连接测试
        time.sleep(1)
        return np.random.random() > 0.3  # 70%成功率
    
    def get_realtime_quotes(self, symbols=None):
        """获取实时行情"""
        if symbols is None:
            symbols = self.get_watchlist_symbols()
        
        quotes = []
        for symbol in symbols:
            quote = self.get_symbol_realtime_quote(symbol)
            if quote:
                quotes.append(quote)
        
        return quotes
    
    def get_symbol_realtime_quote(self, symbol):
        """获取单个标的的实时行情"""
        try:
            # 从数据库获取最新数据
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT timestamp, open, high, low, close, volume, turnover
                FROM market_data 
                WHERE symbol = ?
                ORDER BY timestamp DESC
                LIMIT 1
            ''', (symbol,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                base_price = self.get_base_price(symbol)
                current_price = base_price * (1 + np.random.normal(0, 0.02) / 100)
                
                return {
                    'symbol': symbol,
                    'name': self.get_symbol_name(symbol),
                    'price': round(current_price, 2),
                    'change': round((current_price - base_price) / base_price * 100, 2),
                    'volume': row[5],
                    'turnover': row[6]
                }
            
            return None
            
        except Exception as e:
            print(f"获取{symbol}实时行情失败: {e}")
            return None
    
    def get_symbol_name(self, symbol):
        """获取标的名称"""
        name_map = {
            '000001': '平安银行', '600036': '招商银行', '300750': '宁德时代',
            '000858': '五粮液', '601318': '中国平安', '600519': '贵州茅台'
        }
        return name_map.get(symbol, f"股票{symbol}")
    
    def get_technical_analysis(self, symbol):
        """获取技术分析"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT rsi, macd, macd_signal, macd_histogram, kdj_k, kdj_d, kdj_j,
                   boll_upper, boll_middle, boll_lower
            FROM technical_indicators 
            WHERE symbol = ?
            ORDER BY timestamp DESC
            LIMIT 1
        ''', (symbol,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'rsi': row[0],
                'macd': row[1],
                'macd_signal': row[2],
                'macd_histogram': row[3],
                'kdj_k': row[4],
                'kdj_d': row[5],
                'kdj_j': row[6],
                'boll_upper': row[7],
                'boll_middle': row[8],
                'boll_lower': row[9]
            }
        
        return None
    
    def cleanup_old_data(self):
        """清理旧数据"""
        try:
            retention_days = self.config["storage_config"]["data_retention_days"]
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 删除旧的市场数据
            cursor.execute('DELETE FROM market_data WHERE timestamp < ?', (cutoff_date,))
            
            # 删除旧的新闻数据
            cursor.execute('DELETE FROM news_data WHERE timestamp < ?', (cutoff_date,))
            
            # 删除旧的技术指标
            cursor.execute('DELETE FROM technical_indicators WHERE timestamp < ?', (cutoff_date,))
            
            conn.commit()
            conn.close()
            
            print("旧数据清理完成")
            
        except Exception as e:
            print(f"数据清理失败: {e}")