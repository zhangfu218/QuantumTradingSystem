import os
from dataclasses import dataclass
from typing import Dict, List, Any

@dataclass
class AIConfig:
    models: Dict[str, Dict] = None
    
    def __post_init__(self):
        if self.models is None:
            self.models = {
                "deepseek": {
                    "name": "DeepSeek",
                    "base_url": "https://api.deepseek.com/v1",
                    "enabled": True,
                    "weight": 0.25
                },
                "qwen": {
                    "name": "通义千问", 
                    "base_url": "https://dashscope.aliyuncs.com/api/v1",
                    "enabled": True,
                    "weight": 0.25
                },
                "chatgpt": {
                    "name": "ChatGPT",
                    "base_url": "https://api.openai.com/v1",
                    "enabled": True, 
                    "weight": 0.25
                },
                "gemini": {
                    "name": "Gemini",
                    "base_url": "https://generativelanguage.googleapis.com/v1",
                    "enabled": True,
                    "weight": 0.25
                }
            }

@dataclass
class SystemConfig:
    app_name: str = "量子智能交易系统"
    version: str = "4.0.0"
    
    base_dir: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir: str = os.path.join(base_dir, "data")
    database_path: str = os.path.join(data_dir, "database", "trading_system.db")
    
    memory_config: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.memory_config is None:
            self.memory_config = {
                "max_usage_percent": 0.7,
                "cache_size_limit_mb": 1000,
                "auto_clean_interval": 300,
                "emergency_threshold": 0.85
            }

class ConfigManager:
    def __init__(self):
        self.system_config = SystemConfig()
        self.ai_config = AIConfig()