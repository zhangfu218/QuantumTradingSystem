import aiohttp
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
import akshare as ak
import yfinance as yf
import pandas as pd

class EnhancedDataEngine:
    """增强数据引擎 - 支持故障转移和离线模式"""
    
    def __init__(self, config_manager, memory_manager):
        self.config = config_manager
        self.memory_manager = memory_manager
        self.data_sources = self.initialize_data_sources()
        self.fallback_chain = self.get_fallback_chain()
        self.health_status = {}
        self.offline_mode = False
        self.logger = self.setup_logger()
        self.start_health_monitor()
    
    def setup_logger(self):
        logger = logging.getLogger('EnhancedDataEngine')
        logger.setLevel(logging.INFO)
        return logger
    
    def initialize_data_sources(self) -> Dict[str, Dict]:
        return {
            'akshare': {
                'name': 'AKShare',
                'enabled': True,
                'priority': 1,
                'health_check': self.check_akshare_health,
                'fetch_method': self.fetch_akshare_data,
                'timeout': 10,
                'retry_count': 2
            },
            'yfinance': {
                'name': 'Yahoo Finance',
                'enabled': True,
                'priority': 2,
                'health_check': self.check_yfinance_health,
                'fetch_method': self.fetch_yfinance_data,
                'timeout': 8,
                'retry_count': 3
            },
            'mock': {
                'name': '模拟数据',
                'enabled': True,
                'priority': 3,
                'health_check': lambda: True,
                'fetch_method': self.fetch_mock_data,
                'timeout': 1,
                'retry_count': 0
            }
        }
    
    async def get_data_with_fallback(self, symbol: str, data_type: str, **kwargs) -> Any:
        """核心数据获取方法 - 自动故障转移"""
        cache_key = f"{symbol}_{data_type}"
        
        # 先尝试从缓存获取
        cached_data = await self.get_cached_data(cache_key)
        if cached_data is not None:
            return cached_data
        
        # 在线模式尝试获取数据
        if not self.offline_mode:
            for source_name in self.fallback_chain:
                source = self.data_sources[source_name]
                
                if not await self.is_source_healthy(source_name):
                    continue
                
                try:
                    data = await self.fetch_from_source(source, symbol, data_type, **kwargs)
                    if data is not None:
                        await self.cache_data(cache_key, data, data_type)
                        return data
                except Exception as e:
                    self.logger.warning(f"数据源 {source_name} 获取失败: {e}")
                    await self.mark_source_unhealthy(source_name)
                    continue
        
        # 离线模式或所有数据源失败
        self.logger.info(f"进入离线模式，使用缓存数据: {symbol}")
        mock_data = await self.fetch_mock_data(symbol, data_type, **kwargs)
        await self.cache_data(cache_key, mock_data, data_type, is_fallback=True)
        return mock_data
    
    async def fetch_akshare_data(self, symbol: str, data_type: str, **kwargs):
        """AKShare数据获取"""
        try:
            if data_type == 'realtime':
                # 获取实时数据
                df = ak.stock_zh_a_spot_em()
                if symbol.replace('.', '') in df['代码'].values:
                    stock_data = df[df['代码'] == symbol.replace('.', '')].iloc[0]
                    return {
                        'symbol': symbol,
                        'price': stock_data['最新价'],
                        'change': stock_data['涨跌幅'],
                        'volume': stock_data['成交量'],
                        'amount': stock_data['成交额']
                    }
            return None
        except Exception as e:
            raise Exception(f"AKShare获取失败: {e}")
    
    async def check_akshare_health(self) -> bool:
        """检查AKShare健康状态"""
        try:
            df = ak.stock_zh_a_spot_em()
            return not df.empty
        except:
            return False
    
    def start_health_monitor(self):
        """启动健康监控 - 自动重连"""
        async def health_monitor():
            while True:
                try:
                    await self.check_all_sources_health()
                    
                    # 如果离线但数据源恢复，切换回在线模式
                    if self.offline_mode and await self.any_source_healthy():
                        self.offline_mode = False
                        self.logger.info("数据源恢复，切换回在线模式")
                    
                    await asyncio.sleep(60)
                except Exception as e:
                    self.logger.error(f"健康监控异常: {e}")
                    await asyncio.sleep(30)
        
        asyncio.create_task(health_monitor())
    
    async def any_source_healthy(self) -> bool:
        """检查是否有任何数据源健康"""
        for source_name in self.data_sources:
            if await self.is_source_healthy(source_name):
                return True
        return False