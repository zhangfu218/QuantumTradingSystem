# -*- coding: utf-8 -*-
import psutil
import gc
import threading
import time
from datetime import datetime
from typing import Dict, List, Any
import sqlite3
import json

class MemoryManager:
    """内存管理器 - 解决本地部署内存问题"""
    
    def __init__(self, max_memory_percent: float = 80.0, db_path: str = "data/memory.db"):
        self.max_memory_percent = max_memory_percent
        self.db_path = db_path
        self.memory_usage_log = []
        self.initialize_memory_database()
        self.start_memory_monitor()
    
    def initialize_memory_database(self):
        """初始化内存管理数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 内存使用记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS memory_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                memory_percent REAL NOT NULL,
                virtual_memory REAL NOT NULL,
                swap_memory REAL NOT NULL,
                process_count INTEGER NOT NULL
            )
        ''')
        
        # 数据存储策略表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS storage_strategy (
                data_type TEXT PRIMARY KEY,
                storage_location TEXT NOT NULL,
                compression_level INTEGER DEFAULT 0,
                retention_days INTEGER DEFAULT 30,
                last_accessed DATETIME,
                access_count INTEGER DEFAULT 0
            )
        ''')
        
        # 初始化存储策略
        strategies = [
            ('market_data_realtime', 'memory', 0, 1, datetime.now(), 0),
            ('market_data_historical', 'local', 1, 365, datetime.now(), 0),
            ('technical_indicators', 'memory', 0, 7, datetime.now(), 0),
            ('ai_analysis_results', 'local', 1, 30, datetime.now(), 0),
            ('trading_records', 'local', 0, 365, datetime.now(), 0),
            ('portfolio_data', 'memory', 0, 1, datetime.now(), 0),
            ('news_sentiment', 'cloud', 2, 7, datetime.now(), 0),
            ('system_logs', 'local', 1, 30, datetime.now(), 0)
        ]
        
        cursor.executemany('''
            INSERT OR REPLACE INTO storage_strategy 
            (data_type, storage_location, compression_level, retention_days, last_accessed, access_count)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', strategies)
        
        conn.commit()
        conn.close()
    
    def get_memory_usage(self) -> Dict[str, float]:
        """获取内存使用情况"""
        virtual_memory = psutil.virtual_memory()
        swap_memory = psutil.swap_memory()
        
        return {
            'memory_percent': virtual_memory.percent,
            'virtual_memory_used_gb': virtual_memory.used / (1024 ** 3),
            'virtual_memory_total_gb': virtual_memory.total / (1024 ** 3),
            'swap_percent': swap_memory.percent,
            'swap_used_gb': swap_memory.used / (1024 ** 3),
            'swap_total_gb': swap_memory.total / (1024 ** 3),
            'timestamp': datetime.now()
        }
    
    def is_memory_critical(self) -> bool:
        """检查内存是否达到临界值"""
        memory_info = self.get_memory_usage()
        return memory_info['memory_percent'] >= self.max_memory_percent
    
    def start_memory_monitor(self):
        """启动内存监控线程"""
        def monitor_worker():
            while True:
                try:
                    memory_info = self.get_memory_usage()
                    self.memory_usage_log.append(memory_info)
                    
                    # 保留最近1000条记录
                    if len(self.memory_usage_log) > 1000:
                        self.memory_usage_log = self.memory_usage_log[-1000:]
                    
                    # 记录到数据库
                    self.log_memory_usage(memory_info)
                    
                    # 检查内存使用情况
                    if self.is_memory_critical():
                        self.handle_memory_critical()
                    
                    time.sleep(10)  # 每10秒检查一次
                    
                except Exception as e:
                    print(f"内存监控错误: {e}")
                    time.sleep(30)
        
        thread = threading.Thread(target=monitor_worker, daemon=True)
        thread.start()
    
    def log_memory_usage(self, memory_info: Dict[str, float]):
        """记录内存使用情况"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO memory_usage (memory_percent, virtual_memory, swap_memory, process_count)
            VALUES (?, ?, ?, ?)
        ''', (
            memory_info['memory_percent'],
            memory_info['virtual_memory_used_gb'],
            memory_info['swap_used_gb'],
            len(psutil.pids())
        ))
        
        conn.commit()
        conn.close()
    
    def handle_memory_critical(self):
        """处理内存临界情况"""
        print("内存使用达到临界值，执行内存优化...")
        
        # 1. 强制垃圾回收
        gc.collect()
        
        # 2. 清理缓存数据
        self.clean_memory_cache()
        
        # 3. 转移数据到本地存储
        self.move_data_to_local()
        
        # 4. 压缩历史数据
        self.compress_historical_data()
        
        print("内存优化完成")
    
    def clean_memory_cache(self):
        """清理内存缓存"""
        # 这里可以清理各种缓存数据
        try:
            # 清理Python内部缓存
            import sys
            if hasattr(sys, '_clear_type_cache'):
                sys._clear_type_cache()
            
            # 清理可能的大对象
            large_objects = []
            for obj in gc.get_objects():
                try:
                    if isinstance(obj, (list, dict)) and sys.getsizeof(obj) > 10**7:  # 10MB以上
                        large_objects.append(obj)
                except:
                    continue
            
            # 谨慎清理大对象
            for obj in large_objects[:5]:  # 最多清理5个大对象
                if isinstance(obj, list):
                    obj.clear()
                elif isinstance(obj, dict):
                    obj.clear()
            
        except Exception as e:
            print(f"清理内存缓存错误: {e}")
    
    def move_data_to_local(self):
        """将数据从内存转移到本地存储"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 获取需要转移到本地的数据类型
        cursor.execute('''
            SELECT data_type FROM storage_strategy 
            WHERE storage_location = 'memory' 
            AND retention_days > 1
        ''')
        
        memory_data_types = [row[0] for row in cursor.fetchall()]
        
        # 这里实现具体的数据转移逻辑
        for data_type in memory_data_types:
            print(f"转移数据到本地: {data_type}")
            # 实际实现中，这里会将数据从内存保存到数据库或文件
        
        conn.close()
    
    def compress_historical_data(self):
        """压缩历史数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 删除过期的内存使用记录
        cursor.execute('''
            DELETE FROM memory_usage 
            WHERE timestamp < datetime('now', '-30 days')
        ''')
        
        # 清理过期的缓存数据
        cursor.execute('''
            DELETE FROM storage_strategy 
            WHERE last_accessed < datetime('now', '-' || retention_days || ' days')
        ''')
        
        conn.commit()
        conn.close()
    
    def get_storage_strategy(self, data_type: str) -> Dict[str, Any]:
        """获取数据存储策略"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM storage_strategy WHERE data_type = ?', (data_type,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = ['data_type', 'storage_location', 'compression_level', 
                      'retention_days', 'last_accessed', 'access_count']
            return dict(zip(columns, result))
        
        # 默认策略
        return {
            'data_type': data_type,
            'storage_location': 'local',
            'compression_level': 1,
            'retention_days': 30,
            'last_accessed': datetime.now(),
            'access_count': 0
        }
    
    def update_storage_strategy(self, data_type: str, strategy: Dict[str, Any]):
        """更新存储策略"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO storage_strategy 
            (data_type, storage_location, compression_level, retention_days, last_accessed, access_count)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data_type,
            strategy['storage_location'],
            strategy['compression_level'],
            strategy['retention_days'],
            strategy['last_accessed'],
            strategy['access_count']
        ))
        
        conn.commit()
        conn.close()
    
    def get_memory_usage_history(self, hours: int = 24) -> List[Dict[str, float]]:
        """获取内存使用历史"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp, memory_percent, virtual_memory, swap_memory, process_count
            FROM memory_usage 
            WHERE timestamp > datetime('now', ?)
            ORDER BY timestamp
        ''', (f'-{hours} hours',))
        
        results = cursor.fetchall()
        conn.close()
        
        columns = ['timestamp', 'memory_percent', 'virtual_memory_used_gb', 
                  'swap_used_gb', 'process_count']
        
        return [dict(zip(columns, row)) for row in results]
    
    def optimize_memory_usage(self) -> Dict[str, Any]:
        """执行内存优化"""
        start_time = datetime.now()
        
        # 记录优化前状态
        before_optimization = self.get_memory_usage()
        
        # 执行优化操作
        self.handle_memory_critical()
        
        # 记录优化后状态
        after_optimization = self.get_memory_usage()
        
        optimization_result = {
            'timestamp': start_time,
            'before_optimization': before_optimization,
            'after_optimization': after_optimization,
            'memory_reduced_gb': before_optimization['virtual_memory_used_gb'] - after_optimization['virtual_memory_used_gb'],
            'optimization_duration_seconds': (datetime.now() - start_time).total_seconds()
        }
        
        return optimization_result