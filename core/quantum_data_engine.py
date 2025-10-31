import pandas as pd
import numpy as np
import aiohttp
import asyncio
import sqlite3
import pickle
import zlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import threading
import time
import logging
from dataclasses import dataclass
import psutil

@dataclass
class DataStatus:
    """数据状态"""
    online: bool = True
    last_success: datetime = None
    retry_count: int = 0
    data_sources: Dict[str, bool] = None
    
    def __post_init__(self):
        if self.last_success is None:
            self.last_success = datetime.now()
        if self.data_sources is None:
            self.data_sources = {}

class QuantumDataEngine:
    """量子数据引擎 - 支持全市场多源数据"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.status = DataStatus()
        self.cache = {}
        self.offline_mode = False
        self.health_check_thread = None
        self.setup_database()
        self.start_health_monitor()
        self.logger = self.setup_logger()
        
        # 内存管理
        self.memory_watchdog = MemoryWatchdog(
            max_memory_usage=self.config.system_config.memory_config["max_usage_percent"],
            emergency_threshold=self.config.system_config.memory_config["emergency_threshold"]
        )
    
    def setup_logger(self):
        """设置日志"""
        logger = logging.getLogger('QuantumDataEngine')
        logger.setLevel(logging.INFO)
        return logger
    
    def setup_database(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.config.system_config.database_path)
        
        # 股票数据表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS stock_data (
                symbol TEXT,
                market TEXT,
                timestamp DATETIME,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume REAL,
                amount REAL,
                turnover_rate REAL,
                pe_ratio REAL,
                pb_ratio REAL,
                PRIMARY KEY (symbol, market, timestamp)
            )
        ''')
        
        # 技术指标表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS technical_indicators (
                symbol TEXT,
                timestamp DATETIME,
                ma5 REAL, ma10 REAL, ma20 REAL, ma60 REAL,
                rsi6 REAL, rsi12 REAL, rsi24 REAL,
                macd REAL, macd_signal REAL, macd_hist REAL,
                kdj_k REAL, kdj_d REAL, kdj_j REAL,
                boll_upper REAL, boll_middle REAL, boll_lower REAL,
                PRIMARY KEY (symbol, timestamp)
            )
        ''')
        
        # 新闻舆情表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS news_sentiment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT,
                title TEXT,
                content TEXT,
                sentiment_score REAL,
                impact_level INTEGER,
                publish_time DATETIME,
                source TEXT,
                keywords TEXT
            )
        ''')
        
        # 财务数据表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS financial_data (
                symbol TEXT,
                report_date DATE,
                revenue REAL,
                net_profit REAL,
                eps REAL,
                roe REAL,
                debt_ratio REAL,
                gross_margin REAL,
                PRIMARY KEY (symbol, report_date)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def start_health_monitor(self):
        """启动健康监控"""
        def monitor():
            while True:
                try:
                    self.check_data_sources()
                    self.cleanup_old_cache()
                    time.sleep(60)  # 每分钟检查一次
                except Exception as e:
                    self.logger.error(f"健康监控异常: {e}")
                    time.sleep(30)
        
        self.health_check_thread = threading.Thread(target=monitor, daemon=True)
        self.health_check_thread.start()
    
    async def get_real_time_data(self, symbols: List[str], markets: List[str] = None) -> pd.DataFrame:
        """获取实时行情数据"""
        if not symbols:
            return pd.DataFrame()
        
        # 检查内存使用
        if self.memory_watchdog.is_memory_critical():
            self.enter_emergency_mode()
        
        all_data = []
        tasks = []
        
        for symbol in symbols:
            task = self._fetch_symbol_data(symbol, markets)
            tasks.append(task)
        
        # 批量获取数据
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, dict):
                all_data.append(result)
            elif isinstance(result, Exception):
                self.logger.warning(f"获取数据失败: {result}")
        
        return pd.DataFrame(all_data) if all_data else pd.DataFrame()
    
    async def _fetch_symbol_data(self, symbol: str, markets: List[str] = None) -> Dict:
        """获取单个符号数据"""
        try:
            # 尝试在线获取
            if not self.offline_mode:
                data = await self._fetch_online_data(symbol, markets)
                if data:
                    self.status.last_success = datetime.now()
                    self.status.retry_count = 0
                    return data
            
            # 离线模式或在线获取失败，使用缓存数据
            return await self._get_cached_data(symbol)
            
        except Exception as e:
            self.logger.error(f"获取{symbol}数据异常: {e}")
            return await self._get_cached_data(symbol)
    
    async def _fetch_online_data(self, symbol: str, markets: List[str]) -> Optional[Dict]:
        """在线获取数据"""
        # 这里实现多数据源获取逻辑
        # 包括tushare、akshare、yfinance等
        
        try:
            # 模拟实现
            await asyncio.sleep(0.01)
            
            # 根据symbol类型选择数据源
            if any(market in symbol for market in ['SH', 'SZ', 'BJ']):
                return await self._fetch_ashare_data(symbol)
            elif 'HK' in symbol:
                return await self._fetch_hk_data(symbol)
            elif any(market in symbol for market in ['US', 'NASDAQ', 'NYSE']):
                return await self._fetch_us_data(symbol)
            else:
                return None
                
        except Exception as e:
            self.status.retry_count += 1
            if self.status.retry_count > 3:
                self.offline_mode = True
            raise e
    
    async def get_technical_indicators(self, symbol: str, period: str = '1y') -> pd.DataFrame:
        """获取技术指标"""
        cache_key = f"tech_{symbol}_{period}"
        
        # 检查缓存
        cached = self._get_from_cache(cache_key)
        if cached is not None:
            return cached
        
        try:
            # 计算技术指标
            price_data = await self.get_historical_data(symbol, period)
            if price_data.empty:
                return pd.DataFrame()
            
            indicators = self._calculate_technical_indicators(price_data)
            
            # 缓存结果
            self._save_to_cache(cache_key, indicators)
            
            return indicators
            
        except Exception as e:
            self.logger.error(f"计算技术指标失败 {symbol}: {e}")
            return pd.DataFrame()
    
    def _calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        if df.empty:
            return df
        
        # 移动平均线
        for period in [5, 10, 20, 60]:
            df[f'MA{period}'] = df['close'].rolling(period).mean()
        
        # RSI
        for period in [6, 12, 24]:
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
            rs = gain / loss
            df[f'RSI{period}'] = 100 - (100 / (1 + rs))
        
        # MACD
        exp1 = df['close'].ewm(span=12).mean()
        exp2 = df['close'].ewm(span=26).mean()
        df['MACD'] = exp1 - exp2
        df['MACD_Signal'] = df['MACD'].ewm(span=9).mean()
        df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
        
        # 布林带
        df['BB_Middle'] = df['close'].rolling(20).mean()
        bb_std = df['close'].rolling(20).std()
        df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
        
        # KDJ
        low_min = df['low'].rolling(9).min()
        high_max = df['high'].rolling(9).max()
        rsv = (df['close'] - low_min) / (high_max - low_min) * 100
        df['KDJ_K'] = rsv.ewm(com=2).mean()
        df['KDJ_D'] = df['KDJ_K'].ewm(com=2).mean()
        df['KDJ_J'] = 3 * df['KDJ_K'] - 2 * df['KDJ_D']
        
        return df
    
    def _get_from_cache(self, key: str) -> Any:
        """从缓存获取数据"""
        if key in self.cache:
            data, timestamp = self.cache[key]
            if (datetime.now() - timestamp).seconds < 300:  # 5分钟缓存
                return data
            else:
                del self.cache[key]
        return None
    
    def _save_to_cache(self, key: str, data: Any):
        """保存数据到缓存"""
        # 检查内存使用
        if self.memory_watchdog.is_memory_high():
            self._cleanup_cache()
        
        self.cache[key] = (data, datetime.now())
    
    def _cleanup_cache(self):
        """清理缓存"""
        # LRU策略清理
        if len(self.cache) > 1000:
            # 移除最旧的50个缓存
            oldest_keys = sorted(self.cache.keys(), 
                               key=lambda k: self.cache[k][1])[:50]
            for key in oldest_keys:
                del self.cache[key]
    
    def enter_emergency_mode(self):
        """进入紧急模式"""
        self.offline_mode = True
        self.logger.warning("进入离线模式，使用缓存数据")
        # 清理内存
        self.cache.clear()
        import gc
        gc.collect()

class MemoryWatchdog:
    """内存看门狗"""
    
    def __init__(self, max_memory_usage: float = 0.7, emergency_threshold: float = 0.85):
        self.max_memory_usage = max_memory_usage
        self.emergency_threshold = emergency_threshold
    
    def get_memory_usage(self) -> float:
        """获取内存使用率"""
        return psutil.virtual_memory().percent / 100
    
    def is_memory_high(self) -> bool:
        """内存是否过高"""
        return self.get_memory_usage() > self.max_memory_usage
    
    def is_memory_critical(self) -> bool:
        """内存是否临界"""
        return self.get_memory_usage() > self.emergency_threshold