# 融合配置文件 - 控制新旧系统切换
FUSION_CONFIG = {
    # 功能开关 - 可以逐步开启新功能
    "feature_flags": {
        "use_new_data_manager": True,      # 使用新数据管理器
        "use_ai_engine": True,             # 使用AI引擎
        "use_multi_agents": False,         # 先关闭，后续开启
        "use_new_ui_components": True,     # 使用新UI组件
        "enable_legacy_fallback": True,    # 启用旧系统回退
    },
    
    # 数据源配置
    "data_sources": {
        "primary": "new",  # new 或 legacy
        "fallback": "legacy"
    },
    
    # 分析引擎配置
    "analysis_engines": {
        "primary": "new",
        "fallback": "legacy",
        "consensus_enabled": True  # 是否使用共识机制
    }
}

def is_feature_enabled(feature_name):
    """检查功能是否启用"""
    return FUSION_CONFIG["feature_flags"].get(feature_name, False)

def get_primary_source(service_type):
    """获取主要服务源"""
    if service_type in FUSION_CONFIG:
        return FUSION_CONFIG[service_type]["primary"]
    return "new"