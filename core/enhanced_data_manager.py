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
from typing import Dict, List, Optional, Tuple
import yfinance as yf
import akshare as ak
import warnings
warnings.filterwarnings('ignore')

class EnhancedDataManager:
    """增强版数据管理器 - 支持多数据源和智能数据融合"""
    
    def __init__(self, config_path="config/data_config.json"):
        self.config = self.load_config(config_path)
        self.data_sources = self._initialize_data_sources()
        self.cache_enabled = True
        self.cache_ttl = 300  # 5分钟缓存
        self.data_cache = {}
        
        # 初始化数据库
        self.db_path = "data/enhanced_trading_data.db"
        self.init_database()
        
        # 启动缓存清理线程
        self.start_cache_cleanup_thread()
        
        print("✅ 增强版数据管理器初始化完成")
    
    def load_config(self, config_path):
        """加载配置"""
        default_config = {
            "data_sources": {
                "yfinance": {"enabled": True, "priority": 1, "timeout": 10},
                "akshare": {"enabled": True, "priority": 2, "timeout": 15},
                "alpha_vantage": {"enabled": False, "priority": 3, "timeout": 10},
                "simulated": {"enabled": True, "priority": 4, "timeout": 5}
            },
            "data_fusion": {
                "enable_fusion": True,
                "confidence_threshold": 0.7,
                "max_price_deviation": 0.05  # 5%价格偏差
            },
            "quality_checks": {
                "min_data_points": 20,
                "max_data_gap_days": 7,
                "price_sanity_checks": True
            }
        }
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                self._deep_update(default_config, user_config)
        except:
            print("使用默认数据配置")
        
        return default_config
    
    def _deep_update(self, original, update):
        """深度更新字典"""
        for key, value in update.items():
            if isinstance(value, dict) and key in original and isinstance(original[key], dict):
                self._deep_update(original[key], value)
            else:
                original[key] = value
    
    def _initialize_data_sources(self):
        """初始化数据源"""
        sources = {}
        for source_name, config in self.config["data_sources"].items():
            if config["enabled"]:
                sources[source_name] = {
                    "priority": config["priority"],
                    "timeout": config["timeout"],
                    "last_success": None,
                    "success_rate": 1.0,
                    "response_time": 0
                }
        
        # 按优先级排序
        return dict(sorted(sources.items(), key=lambda x: x[1]["priority"]))
    
    def init_database(self):
        """初始化数据库"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建增强版市场数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS enhanced_market_data (
                symbol TEXT,
                timestamp DATETIME,
                data_source TEXT,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume INTEGER,
                quality_score REAL,
                is_primary BOOLEAN,
                PRIMARY KEY (symbol, timestamp, data_source)
            )
        ''')
        
        # 创建数据源性能表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS data_source_performance (
                data_source TEXT,
                date DATE,
                requests INTEGER,
                successes INTEGER,
                avg_response_time REAL,
                success_rate REAL,
                PRIMARY KEY (data_source, date)
            )
        ''')
        
        # 创建数据质量表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS data_quality_metrics (
                symbol TEXT,
                date DATE,
                completeness REAL,
                consistency REAL,
                timeliness REAL,
                overall_quality REAL,
                PRIMARY KEY (symbol, date)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_stock_data(self, symbol: str, period: str = "6mo") -> pd.DataFrame:
        """获取股票数据 - 多数据源智能融合"""
        cache_key = f"{symbol}_{period}"
        
        # 检查缓存
        cached_data = self._get_cached_data(cache_key)
        if cached_data is not None:
            print(f"使用缓存数据: {symbol}")
            return cached_data
        
        print(f"开始获取 {symbol} 数据，周期: {period}")
        
        # 从多个数据源获取数据
        all_data = self._fetch_from_multiple_sources(symbol, period)
        
        if not all_data:
            print(f"所有数据源都失败，为 {symbol} 生成模拟数据")
            data = self._generate_simulated_data(symbol, period)
        else:
            # 数据融合
            data = self._fuse_data_sources(all_data, symbol)
        
        # 数据质量检查
        quality_score = self._assess_data_quality(data, symbol)
        print(f"{symbol} 数据质量评分: {quality_score:.2f}")
        
        # 保存到数据库
        self._save_enhanced_data(symbol, data, quality_score)
        
        # 缓存数据
        self._set_cached_data(cache_key, data)
        
        return data
    
    def _fetch_from_multiple_sources(self, symbol: str, period: str) -> Dict[str, pd.DataFrame]:
        """从多个数据源获取数据"""
        all_data = {}
        
        for source_name in self.data_sources.keys():
            try:
                data = self._fetch_from_source(source_name, symbol, period)
                if data is not None and not data.empty:
                    all_data[source_name] = data
                    print(f"✅ {source_name} 获取 {symbol} 数据成功，数据点: {len(data)}")
                    
                    # 更新数据源性能
                    self._update_source_performance(source_name, success=True)
                else:
                    print(f"❌ {source_name} 未返回有效数据")
                    self._update_source_performance(source_name, success=False)
                    
            except Exception as e:
                print(f"❌ {source_name} 获取数据失败: {e}")
                self._update_source_performance(source_name, success=False)
        
        return all_data
    
    def _fetch_from_source(self, source: str, symbol: str, period: str) -> Optional[pd.DataFrame]:
        """从指定数据源获取数据"""
        if source == "yfinance":
            return self._get_yfinance_data(symbol, period)
        elif source == "akshare":
            return self._get_akshare_data(symbol, period)
        elif source == "simulated":
            return self._generate_simulated_data(symbol, period)
        else:
            return None
    
    def _get_yfinance_data(self, symbol: str, period: str) -> Optional[pd.DataFrame]:
        """从yfinance获取数据"""
        try:
            # 处理A股代码格式
            if symbol.endswith('.SS') or symbol.endswith('.SZ'):
                # yfinance使用.SS和.SZ后缀
                yf_symbol = symbol
            else:
                # 美股直接使用
                yf_symbol = symbol
            
            stock = yf.Ticker(yf_symbol)
            data = stock.history(period=period)
            
            if data.empty:
                return None
            
            # 确保列名一致
            if 'Volume' not in data.columns:
                data['Volume'] = 0
            
            return data
            
        except Exception as e:
            print(f"yfinance获取{symbol}数据失败: {e}")
            return None
    
    def _get_akshare_data(self, symbol: str, period: str) -> Optional[pd.DataFrame]:
        """从akshare获取数据（主要针对A股）"""
        try:
            # 转换A股代码格式
            if symbol.endswith('.SS'):
                ak_symbol = symbol.replace('.SS', '')
                market = "sh"
            elif symbol.endswith('.SZ'):
                ak_symbol = symbol.replace('.SZ', '')
                market = "sz"
            else:
                # 非A股股票，akshare可能不支持
                return None
            
            # 转换周期参数
            period_map = {
                "1mo": "1",
                "3mo": "3", 
                "6mo": "6",
                "1y": "12"
            }
            period_num = period_map.get(period, "6")
            
            # 获取A股数据
            data = ak.stock_zh_a_hist(symbol=ak_symbol, period="daily", adjust="qfq")
            
            if data is None or data.empty:
                return None
            
            # 转换格式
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
            
        except Exception as e:
            print(f"akshare获取{symbol}数据失败: {e}")
            return None
    
    def _generate_simulated_data(self, symbol: str, period: str) -> pd.DataFrame:
        """生成高质量的模拟数据"""
        days_map = {"1mo": 30, "3mo": 90, "6mo": 180, "1y": 365}
        days = days_map.get(period, 180)
        
        dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
        
        # 根据股票特性生成不同的价格模式
        base_price = self._get_intelligent_base_price(symbol)
        volatility = self._get_stock_volatility(symbol)
        trend = self._get_stock_trend(symbol)
        
        # 生成更真实的股价数据（带趋势和波动性）
        prices = []
        current_price = base_price
        
        for i in range(len(dates)):
            # 基础随机波动
            random_change = np.random.normal(0, volatility)
            
            # 趋势成分
            trend_component = trend * (i / len(dates))
            
            # 组合变化
            total_change = random_change + trend_component
            current_price = max(0.01, current_price * (1 + total_change))
            prices.append(current_price)
        
        # 创建更真实的DataFrame
        df = pd.DataFrame({
            'Open': [p * (1 + np.random.uniform(-0.008, 0.008)) for p in prices],
            'High': [p * (1 + abs(np.random.normal(0, 0.012))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.012))) for p in prices],
            'Close': prices,
            'Volume': np.random.randint(500000, 20000000, len(prices))
        }, index=dates)
        
        # 添加周末数据缺失（模拟真实市场）
        df = df[df.index.dayofweek < 5]  # 只保留周一到周五
        
        return df
    
    def _get_intelligent_base_price(self, symbol: str) -> float:
        """智能获取基础价格"""
        price_map = {
            'AAPL': 180, 'MSFT': 330, 'GOOGL': 2800, 
            'TSLA': 250, 'AMZN': 3500, 'NVDA': 450,
            '000001.SS': 15.0, '600036.SS': 40.0, 
            '300750.SZ': 200.0, '000858.SZ': 160.0
        }
        return price_map.get(symbol, np.random.uniform(10, 500))
    
    def _get_stock_volatility(self, symbol: str) -> float:
        """获取股票波动率特征"""
        volatility_map = {
            'AAPL': 0.018, 'MSFT': 0.016, 'GOOGL': 0.020,
            'TSLA': 0.035, 'AMZN': 0.022, 'NVDA': 0.028,
            '000001.SS': 0.015, '600036.SS': 0.012,
            '300750.SZ': 0.025, '000858.SZ': 0.020
        }
        return volatility_map.get(symbol, 0.02)
    
    def _get_stock_trend(self, symbol: str) -> float:
        """获取股票趋势特征"""
        # 随机生成轻微趋势（-0.001到0.001的日收益率）
        return np.random.uniform(-0.001, 0.001)
    
    def _fuse_data_sources(self, all_data: Dict[str, pd.DataFrame], symbol: str) -> pd.DataFrame:
        """融合多个数据源的数据"""
        if not self.config["data_fusion"]["enable_fusion"] or len(all_data) == 1:
            # 如果不启用融合或只有一个数据源，返回优先级最高的数据
            best_source = min(all_data.keys(), key=lambda x: self.data_sources[x]["priority"])
            return all_data[best_source]
        
        print(f"开始数据融合，可用数据源: {list(all_data.keys())}")
        
        # 找到时间范围最全的数据作为基准
        reference_data = None
        max_points = 0
        
        for source, data in all_data.items():
            if len(data) > max_points:
                max_points = len(data)
                reference_data = data
        
        if reference_data is None:
            return self._generate_simulated_data(symbol, "6mo")
        
        # 创建融合后的数据框架
        fused_data = reference_data.copy()
        
        # 简单融合策略：使用优先级最高的非模拟数据
        for source in sorted(all_data.keys(), key=lambda x: self.data_sources[x]["priority"]):
            if source != "simulated" and source in all_data:
                data = all_data[source]
                if len(data) >= len(fused_data) * 0.8:  # 数据量足够
                    # 检查价格一致性
                    if self._check_price_consistency(fused_data, data):
                        fused_data = data
                        print(f"选择 {source} 作为主要数据源")
                        break
        
        return fused_data
    
    def _check_price_consistency(self, data1: pd.DataFrame, data2: pd.DataFrame) -> bool:
        """检查两个数据源的价格一致性"""
        if data1.empty or data2.empty:
            return False
        
        # 找到共同的时间点
        common_dates = data1.index.intersection(data2.index)
        if len(common_dates) < 5:
            return True  # 数据点太少，无法比较
        
        # 比较收盘价
        closes1 = data1.loc[common_dates, 'Close']
        closes2 = data2.loc[common_dates, 'Close']
        
        # 计算价格偏差
        price_diff = np.abs((closes1 - closes2) / closes1)
        avg_diff = price_diff.mean()
        
        max_allowed = self.config["data_fusion"]["max_price_deviation"]
        is_consistent = avg_diff < max_allowed
        
        print(f"数据一致性检查: 平均偏差 {avg_diff:.3f}, 一致性: {is_consistent}")
        
        return is_consistent
    
    def _assess_data_quality(self, data: pd.DataFrame, symbol: str) -> float:
        """评估数据质量"""
        if data is None or data.empty:
            return 0.0
        
        quality_metrics = {}
        
        # 1. 完整性检查
        completeness = self._check_completeness(data)
        quality_metrics['completeness'] = completeness
        
        # 2. 一致性检查
        consistency = self._check_consistency(data)
        quality_metrics['consistency'] = consistency
        
        # 3. 及时性检查
        timeliness = self._check_timeliness(data)
        quality_metrics['timeliness'] = timeliness
        
        # 4. 合理性检查
        reasonableness = self._check_reasonableness(data, symbol)
        quality_metrics['reasonableness'] = reasonableness
        
        # 综合质量评分
        weights = {
            'completeness': 0.3,
            'consistency': 0.25,
            'timeliness': 0.2,
            'reasonableness': 0.25
        }
        
        total_score = 0
        for metric, score in quality_metrics.items():
            total_score += score * weights.get(metric, 0.25)
        
        # 保存质量指标
        self._save_quality_metrics(symbol, quality_metrics, total_score)
        
        return total_score
    
    def _check_completeness(self, data: pd.DataFrame) -> float:
        """检查数据完整性"""
        required_fields = ['Open', 'High', 'Low', 'Close', 'Volume']
        missing_fields = [field for field in required_fields if field not in data.columns]
        
        if missing_fields:
            return 0.5
        
        # 检查缺失值
        null_count = data.isnull().sum().sum()
        completeness = 1.0 - (null_count / (len(data) * len(required_fields)))
        
        # 检查数据点数量
        min_points = self.config["quality_checks"]["min_data_points"]
        if len(data) < min_points:
            completeness *= 0.7
        
        return max(0.1, completeness)
    
    def _check_consistency(self, data: pd.DataFrame) -> float:
        """检查数据一致性"""
        if len(data) < 2:
            return 0.5
        
        consistency_issues = 0
        
        # 检查高价是否总是>=低价
        high_low_issues = (data['High'] < data['Low']).sum()
        consistency_issues += high_low_issues
        
        # 检查收盘价是否在高低价范围内
        close_range_issues = ((data['Close'] < data['Low']) | (data['Close'] > data['High'])).sum()
        consistency_issues += close_range_issues
        
        # 检查成交量是否为负
        volume_issues = (data['Volume'] < 0).sum()
        consistency_issues += volume_issues
        
        total_checks = len(data) * 3  # 三种检查
        consistency = 1.0 - (consistency_issues / total_checks)
        
        return max(0.1, consistency)
    
    def _check_timeliness(self, data: pd.DataFrame) -> float:
        """检查数据及时性"""
        if data.empty:
            return 0.5
        
        # 检查最新数据的时间
        latest_date = data.index.max()
        days_since_update = (datetime.now() - latest_date).days
        
        if days_since_update <= 1:
            timeliness = 1.0
        elif days_since_update <= 3:
            timeliness = 0.8
        elif days_since_update <= 7:
            timeliness = 0.5
        else:
            timeliness = 0.2
        
        # 检查数据连续性
        date_diffs = np.diff(data.index)
        if len(date_diffs) > 0:
            max_gap = max([diff.days for diff in date_diffs])
            max_allowed_gap = self.config["quality_checks"]["max_data_gap_days"]
            if max_gap > max_allowed_gap:
                timeliness *= 0.7
        
        return timeliness
    
    def _check_reasonableness(self, data: pd.DataFrame, symbol: str) -> float:
        """检查数据合理性"""
        if len(data) < 5:
            return 0.5
        
        reasonableness = 1.0
        
        # 检查价格变化的合理性
        price_changes = data['Close'].pct_change().dropna()
        extreme_moves = (np.abs(price_changes) > 0.2).sum()  # 单日涨跌超过20%
        
        if extreme_moves > len(price_changes) * 0.05:  # 超过5%的极端波动
            reasonableness *= 0.7
        
        # 检查成交量的合理性
        volume_mean = data['Volume'].mean()
        if volume_mean < 1000:  # 成交量太低
            reasonableness *= 0.8
        
        return reasonableness
    
    def _save_enhanced_data(self, symbol: str, data: pd.DataFrame, quality_score: float):
        """保存增强数据到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for timestamp, row in data.iterrows():
            cursor.execute('''
                INSERT OR REPLACE INTO enhanced_market_data 
                (symbol, timestamp, data_source, open, high, low, close, volume, quality_score, is_primary)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                symbol, timestamp, 'fused',
                row.get('Open', 0), row.get('High', 0), row.get('Low', 0), row.get('Close', 0),
                row.get('Volume', 0), quality_score, True
            ))
        
        conn.commit()
        conn.close()
    
    def _save_quality_metrics(self, symbol: str, metrics: Dict, overall_quality: float):
        """保存质量指标"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO data_quality_metrics 
            (symbol, date, completeness, consistency, timeliness, overall_quality)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            symbol, datetime.now().date(),
            metrics.get('completeness', 0.5),
            metrics.get('consistency', 0.5),
            metrics.get('timeliness', 0.5),
            overall_quality
        ))
        
        conn.commit()
        conn.close()
    
    def _update_source_performance(self, source: str, success: bool):
        """更新数据源性能指标"""
        today = datetime.now().date()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 获取现有记录
        cursor.execute('''
            SELECT requests, successes, avg_response_time 
            FROM data_source_performance 
            WHERE data_source = ? AND date = ?
        ''', (source, today))
        
        result = cursor.fetchone()
        
        if result:
            requests, successes, avg_time = result
            requests += 1
            successes += 1 if success else 0
            success_rate = successes / requests
        else:
            requests = 1
            successes = 1 if success else 0
            success_rate = successes / requests
            avg_time = 0
        
        # 更新记录
        cursor.execute('''
            INSERT OR REPLACE INTO data_source_performance 
            (data_source, date, requests, successes, avg_response_time, success_rate)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (source, today, requests, successes, avg_time, success_rate))
        
        conn.commit()
        conn.close()
        
        # 更新内存中的性能数据
        if source in self.data_sources:
            self.data_sources[source]["success_rate"] = success_rate
            self.data_sources[source]["last_success"] = datetime.now() if success else None
    
    def _get_cached_data(self, key: str) -> Optional[pd.DataFrame]:
        """获取缓存数据"""
        if not self.cache_enabled:
            return None
        
        if key in self.data_cache:
            timestamp, data = self.data_cache[key]
            if (datetime.now() - timestamp).total_seconds() < self.cache_ttl:
                return data
            else:
                del self.data_cache[key]
        
        return None
    
    def _set_cached_data(self, key: str, data: pd.DataFrame):
        """设置缓存数据"""
        if not self.cache_enabled:
            return
        
        self.data_cache[key] = (datetime.now(), data)
    
    def start_cache_cleanup_thread(self):
        """启动缓存清理线程"""
        def cleanup_worker():
            while True:
                try:
                    self._cleanup_expired_cache()
                    time.sleep(60)  # 每分钟清理一次
                except Exception as e:
                    print(f"缓存清理错误: {e}")
                    time.sleep(30)
        
        thread = threading.Thread(target=cleanup_worker, daemon=True)
        thread.start()
    
    def _cleanup_expired_cache(self):
        """清理过期缓存"""
        current_time = datetime.now()
        expired_keys = []
        
        for key, (timestamp, _) in self.data_cache.items():
            if (current_time - timestamp).total_seconds() > self.cache_ttl:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.data_cache[key]
        
        if expired_keys:
            print(f"清理了 {len(expired_keys)} 个过期缓存")
    
    def get_data_quality_report(self, symbol: str = None) -> pd.DataFrame:
        """获取数据质量报告"""
        conn = sqlite3.connect(self.db_path)
        
        if symbol:
            query = '''
                SELECT symbol, date, completeness, consistency, timeliness, overall_quality
                FROM data_quality_metrics 
                WHERE symbol = ?
                ORDER BY date DESC
            '''
            df = pd.read_sql_query(query, conn, params=(symbol,))
        else:
            query = '''
                SELECT symbol, date, completeness, consistency, timeliness, overall_quality
                FROM data_quality_metrics 
                ORDER BY date DESC
            '''
            df = pd.read_sql_query(query, conn)
        
        conn.close()
        return df
    
    def get_source_performance_report(self) -> pd.DataFrame:
        """获取数据源性能报告"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT data_source, date, requests, successes, success_rate, avg_response_time
            FROM data_source_performance 
            ORDER BY date DESC, data_source
        '''
        df = pd.read_sql_query(query, conn)
        
        conn.close()
        return df
    
    def get_available_symbols(self) -> List[str]:
        """获取可用的股票代码列表"""
        return [
            'AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN', 'NVDA', 'META',
            '000001.SS', '600036.SS', '300750.SZ', '000858.SZ',
            '601318.SS', '600519.SS', '601888.SS'
        ]