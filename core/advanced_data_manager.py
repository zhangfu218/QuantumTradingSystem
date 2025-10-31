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
from typing import Dict, List, Optional, Tuple
import akshare as ak
import yfinance as yf

class AdvancedDataManager:
    """高级数据管理器 - 支持多数据源和数据质量监控"""
    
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
        
        # 数据源优先级
        self.data_source_priority = [
            'yfinance',  # 免费，数据质量好
            'akshare',   # 免费，A股数据全
            'simulated'  # 模拟数据
        ]
        
        # 启动数据更新线程
        self.start_data_update_thread()
    
    def load_config(self, config_path):
        """加载配置"""
        default_config = {
            "data_sources": {
                "yfinance": {"enabled": True, "priority": 1},
                "akshare": {"enabled": True, "priority": 2},
                "simulated": {"enabled": True, "priority": 3}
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
            },
            "data_quality": {
                "min_data_points": 100,
                "max_allowed_gap_days": 7,
                "required_fields": ['Open', 'High', 'Low', 'Close', 'Volume']
            }
        }
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                # 深度合并配置
                self.deep_update(default_config, user_config)
        except:
            print("使用默认数据配置")
        
        return default_config
    
    def deep_update(self, original, update):
        """深度更新字典"""
        for key, value in update.items():
            if isinstance(value, dict) and key in original and isinstance(original[key], dict):
                self.deep_update(original[key], value)
            else:
                original[key] = value
    
    def init_database(self):
        """初始化数据库"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建市场数据表（增加数据源字段）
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
                data_source TEXT,
                data_quality REAL,
                PRIMARY KEY (symbol, timestamp, data_source)
            )
        ''')
        
        # 创建数据质量监控表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS data_quality_metrics (
                symbol TEXT,
                data_source TEXT,
                check_date DATE,
                completeness REAL,
                timeliness REAL,
                accuracy REAL,
                total_score REAL,
                PRIMARY KEY (symbol, data_source, check_date)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_stock_data(self, symbol: str, period: str = "6mo") -> pd.DataFrame:
        """获取股票数据 - 多数据源支持"""
        data_sources = self._get_available_data_sources()
        
        for source in data_sources:
            try:
                data = self._get_data_from_source(source, symbol, period)
                if data is not None and not data.empty:
                    # 检查数据质量
                    quality_score = self._assess_data_quality(data, symbol)
                    if quality_score > 0.7:  # 质量阈值
                        print(f"使用数据源 {source} 获取 {symbol} 数据，质量评分: {quality_score:.2f}")
                        self._save_market_data(symbol, data, source, quality_score)
                        return data
                    else:
                        print(f"数据源 {source} 的数据质量不足: {quality_score:.2f}")
            except Exception as e:
                print(f"数据源 {source} 获取 {symbol} 数据失败: {e}")
                continue
        
        # 所有数据源都失败，返回模拟数据
        print(f"所有数据源失败，为 {symbol} 生成模拟数据")
        return self._generate_simulated_data(symbol, period)
    
    def _get_available_data_sources(self) -> List[str]:
        """获取可用的数据源列表（按优先级排序）"""
        enabled_sources = []
        for source, config in self.config['data_sources'].items():
            if config.get('enabled', False):
                enabled_sources.append(source)
        
        # 按优先级排序
        enabled_sources.sort(key=lambda x: self.config['data_sources'][x].get('priority', 99))
        return enabled_sources
    
    def _get_data_from_source(self, source: str, symbol: str, period: str) -> pd.DataFrame:
        """从指定数据源获取数据"""
        if source == 'yfinance':
            return self._get_yfinance_data(symbol, period)
        elif source == 'akshare':
            return self._get_akshare_data(symbol, period)
        elif source == 'simulated':
            return self._generate_simulated_data(symbol, period)
        else:
            return None
    
    def _get_yfinance_data(self, symbol: str, period: str) -> pd.DataFrame:
        """从yfinance获取数据"""
        try:
            # 美股数据
            if not symbol.endswith('.SS') and not symbol.endswith('.SZ'):
                stock = yf.Ticker(symbol)
                data = stock.history(period=period)
                return data
            else:
                # yfinance也支持部分A股，但需要正确的代码格式
                # 例如：000001.SZ -> 000001.SZ
                stock = yf.Ticker(symbol)
                data = stock.history(period=period)
                return data
        except Exception as e:
            print(f"yfinance获取{symbol}数据失败: {e}")
            return None
    
    def _get_akshare_data(self, symbol: str, period: str) -> pd.DataFrame:
        """从akshare获取数据（主要针对A股）"""
        try:
            # 转换周期参数
            period_map = {
                "1mo": "1",
                "3mo": "3",
                "6mo": "6",
                "1y": "12"
            }
            period_num = period_map.get(period, "6")
            
            # A股数据
            if symbol.endswith('.SS'):
                ak_symbol = symbol.replace('.SS', '')
                data = ak.stock_zh_a_hist(symbol=ak_symbol, period="daily", adjust="qfq")
            elif symbol.endswith('.SZ'):
                ak_symbol = symbol.replace('.SZ', '')
                data = ak.stock_zh_a_hist(symbol=ak_symbol, period="daily", adjust="qfq")
            else:
                # 尝试获取美股数据（akshare对美股支持有限）
                return None
            
            # 转换格式
            if data is not None and not data.empty:
                data['Date'] = pd.to_datetime(data['日期'])
                data.set_index('Date', inplace=True)
                data.rename(columns={
                    '开盘': 'Open', '最高': 'High', 
                    '最低': 'Low', '收盘': 'Close', '成交量': 'Volume'
                }, inplace=True)
                
                # 只保留需要的列
                data = data[['Open', 'High', 'Low', 'Close', 'Volume']]
                
                # 根据period参数裁剪数据
                end_date = datetime.now()
                start_date = end_date - timedelta(days=int(period_num) * 30)
                data = data[(data.index >= start_date) & (data.index <= end_date)]
                
                return data
            else:
                return None
                
        except Exception as e:
            print(f"akshare获取{symbol}数据失败: {e}")
            return None
    
    def _generate_simulated_data(self, symbol: str, period: str) -> pd.DataFrame:
        """生成模拟数据"""
        days_map = {"1mo": 30, "3mo": 90, "6mo": 180, "1y": 365}
        days = days_map.get(period, 180)
        
        dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
        
        # 根据股票代码生成不同的基准价格
        base_price = self._get_base_price(symbol)
        
        # 生成模拟价格数据（几何布朗运动）
        prices = []
        current_price = base_price
        
        for i in range(len(dates)):
            # 随机波动（均值为0，标准差为0.02）
            change = np.random.normal(0, 0.02)
            current_price = max(0.1, current_price * (1 + change))
            prices.append(current_price)
        
        # 创建DataFrame
        df = pd.DataFrame({
            'Open': [p * (1 + np.random.uniform(-0.01, 0.01)) for p in prices],
            'High': [p * (1 + abs(np.random.normal(0, 0.015))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.015))) for p in prices],
            'Close': prices,
            'Volume': np.random.randint(1000000, 10000000, len(prices))
        }, index=dates)
        
        return df
    
    def _get_base_price(self, symbol: str) -> float:
        """获取基础价格（模拟）"""
        price_map = {
            'AAPL': 150, 'MSFT': 300, 'GOOGL': 2500, 
            'TSLA': 200, 'AMZN': 3300, '000001': 13.25, 
            '600036': 36.82, '300750': 185.60
        }
        return price_map.get(symbol, 100.0)
    
    def _assess_data_quality(self, data: pd.DataFrame, symbol: str) -> float:
        """评估数据质量"""
        if data is None or data.empty:
            return 0.0
        
        required_fields = self.config['data_quality']['required_fields']
        min_data_points = self.config['data_quality']['min_data_points']
        max_gap_days = self.config['data_quality']['max_allowed_gap_days']
        
        # 1. 完整性检查
        completeness_score = 0.0
        if all(field in data.columns for field in required_fields):
            completeness_score = 1.0
        else:
            missing_fields = [field for field in required_fields if field not in data.columns]
            print(f"数据缺少必要字段: {missing_fields}")
            completeness_score = 0.5
        
        # 2. 数据量检查
        data_points_score = min(1.0, len(data) / min_data_points)
        
        # 3. 时间连续性检查
        timeliness_score = 1.0
        if len(data) > 1:
            data_sorted = data.sort_index()
            date_diffs = np.diff(data_sorted.index)
            max_gap = max(date_diffs).days if hasattr(max(date_diffs), 'days') else 0
            if max_gap > max_gap_days:
                timeliness_score = 0.5
        
        # 4. 数据合理性检查
        accuracy_score = 1.0
        for field in ['Open', 'High', 'Low', 'Close']:
            if field in data.columns:
                # 检查是否有负值
                if (data[field] < 0).any():
                    accuracy_score = min(accuracy_score, 0.5)
                
                # 检查High是否总是>=Low
                if field == 'High' and 'Low' in data.columns:
                    if (data['High'] < data['Low']).any():
                        accuracy_score = min(accuracy_score, 0.3)
        
        # 综合评分
        total_score = (
            completeness_score * 0.3 +
            data_points_score * 0.3 +
            timeliness_score * 0.2 +
            accuracy_score * 0.2
        )
        
        return total_score
    
    def _save_market_data(self, symbol: str, data: pd.DataFrame, source: str, quality: float):
        """保存市场数据到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for timestamp, row in data.iterrows():
            cursor.execute('''
                INSERT OR REPLACE INTO market_data 
                (symbol, timestamp, open, high, low, close, volume, turnover, data_source, data_quality)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                symbol, timestamp, 
                row.get('Open', 0), row.get('High', 0), row.get('Low', 0), row.get('Close', 0),
                row.get('Volume', 0), row.get('Turnover', 0),
                source, quality
            ))
        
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
            
            # 更新数据质量指标
            self.update_data_quality_metrics()
            
            print(f"数据更新完成: {datetime.now()}")
            
        except Exception as e:
            print(f"数据更新失败: {e}")
            raise e
    
    def update_market_data(self):
        """更新市场数据"""
        symbols = self.get_watchlist_symbols()
        
        for symbol in symbols:
            try:
                data = self.get_stock_data(symbol, "1mo")  # 更新最近一个月的数据
                if data is not None:
                    print(f"更新 {symbol} 数据成功，数据点: {len(data)}")
            except Exception as e:
                print(f"更新 {symbol} 数据失败: {e}")
    
    def update_data_quality_metrics(self):
        """更新数据质量指标"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 获取所有股票代码和数据源
        cursor.execute('SELECT DISTINCT symbol, data_source FROM market_data')
        symbol_sources = cursor.fetchall()
        
        for symbol, source in symbol_sources:
            try:
                # 获取该股票的最新数据
                cursor.execute('''
                    SELECT timestamp, data_quality FROM market_data 
                    WHERE symbol = ? AND data_source = ?
                    ORDER BY timestamp DESC LIMIT 100
                ''', (symbol, source))
                
                records = cursor.fetchall()
                if not records:
                    continue
                
                # 计算平均质量分数
                qualities = [r[1] for r in records if r[1] is not None]
                avg_quality = np.mean(qualities) if qualities else 0.5
                
                # 插入质量指标
                cursor.execute('''
                    INSERT OR REPLACE INTO data_quality_metrics 
                    (symbol, data_source, check_date, completeness, timeliness, accuracy, total_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (symbol, source, datetime.now().date(), avg_quality, avg_quality, avg_quality, avg_quality))
                
            except Exception as e:
                print(f"更新{symbol}({source})数据质量指标失败: {e}")
        
        conn.commit()
        conn.close()
    
    def get_watchlist_symbols(self):
        """获取监控标的列表"""
        return ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN', '000001.SZ', '600036.SS', '300750.SZ']
    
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
        # 尝试从yfinance获取一个常用股票的数据
        try:
            data = yf.Ticker("AAPL").history(period="1d")
            return data is not None and not data.empty
        except:
            return False
    
    def get_data_quality_report(self, symbol: str = None) -> pd.DataFrame:
        """获取数据质量报告"""
        conn = sqlite3.connect(self.db_path)
        
        if symbol:
            query = '''
                SELECT symbol, data_source, check_date, total_score 
                FROM data_quality_metrics 
                WHERE symbol = ?
                ORDER BY check_date DESC
            '''
            df = pd.read_sql_query(query, conn, params=(symbol,))
        else:
            query = '''
                SELECT symbol, data_source, check_date, total_score 
                FROM data_quality_metrics 
                ORDER BY check_date DESC
            '''
            df = pd.read_sql_query(query, conn)
        
        conn.close()
        return df