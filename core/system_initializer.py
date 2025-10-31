import streamlit as st
import time

class InitializationError(Exception):
    pass

def simulate_system_initialization():
    """独立的系统初始化流程，负责显示进度与状态"""
    progress_bar = st.sidebar.progress(0)
    status_text = st.sidebar.empty()
    
    steps = [
        "加载配置系统...",
        "初始化数据引擎...",
        "连接AI服务...",
        "启动交易接口...",
        "系统自检..."
    ]
    
    try:
        for i, step in enumerate(steps):
            status_text.text(f"🔄 {step}")
            progress_bar.progress(int((i + 1) * 100 / len(steps)))
            time.sleep(0.5)
        status_text.text("✅ 系统初始化完成")
        time.sleep(0.5)
    except Exception as e:
        raise InitializationError(str(e))
    finally:
        status_text.empty()
        progress_bar.empty()