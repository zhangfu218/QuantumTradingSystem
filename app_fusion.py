import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import sys
import os

# 添加路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from core.fusion_bridge import fusion_bridge
except Exception as e:
    st.error(f"导入融合桥接器失败: {e}")
    fusion_bridge = None

try:
    from config.fusion_config import is_feature_enabled
except:
    # 如果配置文件不存在，使用默认函数
    def is_feature_enabled(feature_name):
        return True

class FusionTradingApp:
    def __init__(self):
        self.setup_page()
        self.fusion = fusion_bridge
        
        # 初始化会话状态
        if 'selected_stocks' not in st.session_state:
            st.session_state.selected_stocks = ['AAPL', 'MSFT', 'GOOGL']
        if 'system_status' not in st.session_state:
            st.session_state.system_status = self._get_system_status()
        if 'selected_page' not in st.session_state:
            st.session_state.selected_page = "🏠 系统概览"
    
    def _get_system_status(self):
        """安全地获取系统状态"""
        if self.fusion is None:
            return {
                "legacy_system_available": False,
                "new_data_manager_available": False,
                "new_ai_engine_available": False,
                "new_agents_available": False,
                "setup_complete": False
            }
        try:
            return self.fusion.get_system_status()
        except Exception as e:
            st.error(f"获取系统状态失败: {e}")
            return {
                "legacy_system_available": False,
                "new_data_manager_available": False,
                "new_ai_engine_available": False,
                "new_agents_available": False,
                "setup_complete": False
            }
    
    def setup_page(self):
        """页面设置"""
        st.set_page_config(
            page_title="融合AI交易系统",
            page_icon="🔄",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # 自定义CSS
        st.markdown("""
        <style>
        .fusion-card { 
            background-color: #1e2130; 
            padding: 15px; 
            border-radius: 10px;
            margin: 10px 0;
            border-left: 5px solid #00d4aa;
        }
        .legacy-system { border-left-color: #ff6b6b; }
        .new-system { border-left-color: #4ecdc4; }
        .consensus { border-left-color: #ffd93d; }
        .error-card { border-left-color: #ff4757; }
        </style>
        """, unsafe_allow_html=True)
    
    def render_sidebar(self):
        """渲染侧边栏"""
        with st.sidebar:
            st.title("🔄 融合AI交易系统")
            st.markdown("**新旧系统完美融合**")
            st.markdown("---")
            
            # 系统状态显示
            st.subheader("系统状态")
            status = st.session_state.system_status
            
            # 安全地获取状态值
            legacy_available = status.get("legacy_system_available", False)
            new_data_available = status.get("new_data_manager_available", False)
            new_ai_available = status.get("new_ai_engine_available", False)
            new_agents_available = status.get("new_agents_available", False)
            
            col1, col2 = st.columns(2)
            with col1:
                st.write("旧系统:", "✅" if legacy_available else "❌")
                st.write("新数据:", "✅" if new_data_available else "❌")
            with col2:
                st.write("新AI:", "✅" if new_ai_available else "❌")
                st.write("智能体:", "✅" if new_agents_available else "❌")
            
            st.markdown("---")
            
            # 导航菜单
            st.subheader("导航")
            page_options = ["🏠 系统概览", "📊 数据质量", "🤖 股票分析"]
            selected_page = st.radio("选择页面", page_options, index=page_options.index(st.session_state.selected_page))
            
            st.session_state.selected_page = selected_page
            
            st.markdown("---")
            
            # 股票管理（只在分析页面显示）
            if selected_page == "🤖 股票分析":
                self._render_stock_management()
            
            st.markdown("---")
            
            # 功能控制
            st.subheader("功能控制")
            if st.button("🔄 刷新系统状态"):
                st.session_state.system_status = self._get_system_status()
                st.rerun()
    
    def _render_stock_management(self):
        """渲染股票管理部分"""
        st.subheader("股票监控")
        new_stock = st.text_input("添加股票代码", "AAPL")
        col_add, col_clear = st.columns(2)
        
        with col_add:
            if st.button("添加", use_container_width=True):
                if new_stock and new_stock.upper() not in st.session_state.selected_stocks:
                    st.session_state.selected_stocks.append(new_stock.upper())
                    st.rerun()
        
        with col_clear:
            if st.button("清空", use_container_width=True):
                st.session_state.selected_stocks = []
                st.rerun()
        
        # 显示当前股票
        st.write("当前监控:")
        for stock in st.session_state.selected_stocks:
            st.write(f"📊 {stock}")
    
    def render_system_overview(self):
        """渲染系统概览"""
        st.title("🔄 融合AI交易系统")
        st.markdown("**新旧系统协同工作，提供更可靠的分析结果**")
        
        # 系统状态卡片
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("监控股票", len(st.session_state.selected_stocks))
        
        with col2:
            status = st.session_state.system_status
            # 计算可用系统数量
            available_count = sum([
                status.get("legacy_system_available", False),
                status.get("new_data_manager_available", False),
                status.get("new_ai_engine_available", False),
                status.get("new_agents_available", False)
            ])
            st.metric("可用系统", f"{available_count}/4")
        
        with col3:
            status = st.session_state.system_status
            if status.get("new_data_manager_available", False):
                data_source = "新系统"
            elif status.get("legacy_system_available", False):
                data_source = "旧系统"
            else:
                data_source = "模拟数据"
            st.metric("数据源", data_source)
        
        with col4:
            status = st.session_state.system_status
            if status.get("new_ai_engine_available", False) and status.get("legacy_system_available", False):
                analysis_engine = "融合模式"
            elif status.get("new_ai_engine_available", False):
                analysis_engine = "新系统"
            elif status.get("legacy_system_available", False):
                analysis_engine = "旧系统"
            else:
                analysis_engine = "简单分析"
            st.metric("分析引擎", analysis_engine)
        
        st.markdown("---")
        
        # 系统介绍
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🎯 系统特色")
            st.markdown("""
            - **智能融合**: 新旧系统优势互补
            - **多源数据**: 支持多种数据源智能选择
            - **AI分析**: 四大AI模型协同分析
            - **实时监控**: 持续跟踪市场变化
            - **风险控制**: 多层风险预警机制
            """)
        
        with col2:
            st.subheader("🚀 使用指南")
            st.markdown("""
            1. 在侧边栏选择页面
            2. 查看系统状态和数据质量
            3. 添加关注的股票代码
            4. 获取AI分析和投资建议
            5. 根据信号制定交易策略
            """)
    
    def render_data_quality_dashboard(self):
        """渲染数据质量仪表板"""
        st.title("📊 数据质量监控")
        
        if self.fusion is None or self.fusion.new_system.data_manager is None:
            st.error("数据管理器不可用")
            return
        
        try:
            # 获取数据质量报告
            quality_df = self.fusion.new_system.data_manager.get_data_quality_report()
            performance_df = self.fusion.new_system.data_manager.get_source_performance_report()
            
            # 数据质量概览
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if not quality_df.empty:
                    avg_quality = quality_df['overall_quality'].mean()
                    st.metric("平均数据质量", f"{avg_quality:.2%}")
                else:
                    st.metric("平均数据质量", "N/A")
            
            with col2:
                if not quality_df.empty:
                    monitored_symbols = quality_df['symbol'].nunique()
                    st.metric("监控股票数量", monitored_symbols)
                else:
                    st.metric("监控股票数量", "0")
            
            with col3:
                if not performance_df.empty:
                    avg_success_rate = performance_df['success_rate'].mean()
                    st.metric("平均成功率", f"{avg_success_rate:.2%}")
                else:
                    st.metric("平均成功率", "N/A")
            
            with col4:
                if not performance_df.empty:
                    total_requests = performance_df['requests'].sum()
                    st.metric("总请求数", total_requests)
                else:
                    st.metric("总请求数", "0")
            
            st.markdown("---")
            
            # 数据质量详情
            tab1, tab2, tab3 = st.tabs(["📈 质量趋势", "🔧 数据源性能", "📋 详细报告"])
            
            with tab1:
                self._render_quality_trends(quality_df)
            
            with tab2:
                self._render_source_performance(performance_df)
            
            with tab3:
                self._render_detailed_reports(quality_df, performance_df)
        
        except Exception as e:
            st.error(f"生成数据质量报告失败: {e}")
            st.info("这可能是由于数据管理器尚未完全初始化或没有数据记录")
    
    def _render_quality_trends(self, quality_df):
        """渲染质量趋势图"""
        if quality_df.empty:
            st.info("暂无数据质量记录")
            return
        
        # 按日期和股票分组
        quality_by_date = quality_df.groupby('date')['overall_quality'].mean().reset_index()
        
        # 创建趋势图
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=quality_by_date['date'],
            y=quality_by_date['overall_quality'],
            mode='lines+markers',
            name='平均质量',
            line=dict(color='#00d4aa', width=3)
        ))
        
        fig.update_layout(
            title="数据质量趋势",
            xaxis_title="日期",
            yaxis_title="质量评分",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # 各股票质量分布
        st.subheader("各股票质量分布")
        latest_quality = quality_df.sort_values('date').groupby('symbol').tail(1)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # 质量分布直方图
            fig_hist = go.Figure()
            fig_hist.add_trace(go.Histogram(
                x=latest_quality['overall_quality'],
                nbinsx=10,
                marker_color='#4ecdc4'
            ))
            fig_hist.update_layout(
                title="质量分布",
                xaxis_title="质量评分",
                yaxis_title="股票数量",
                height=300
            )
            st.plotly_chart(fig_hist, use_container_width=True)
        
        with col2:
            # 质量评分表格
            st.dataframe(
                latest_quality[['symbol', 'overall_quality', 'completeness', 'consistency', 'timeliness']]
                .round(3)
                .sort_values('overall_quality', ascending=False),
                height=300
            )
    
    def _render_source_performance(self, performance_df):
        """渲染数据源性能"""
        if performance_df.empty:
            st.info("暂无数据源性能记录")
            return
        
        # 最新性能数据
        latest_performance = performance_df.sort_values('date').groupby('data_source').tail(1)
        
        # 性能指标
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.subheader("成功率排名")
            success_ranking = latest_performance[['data_source', 'success_rate']].sort_values('success_rate', ascending=False)
            for _, row in success_ranking.iterrows():
                st.write(f"🔹 {row['data_source']}: {row['success_rate']:.2%}")
        
        with col2:
            st.subheader("请求量排名")
            request_ranking = latest_performance[['data_source', 'requests']].sort_values('requests', ascending=False)
            for _, row in request_ranking.iterrows():
                st.write(f"🔹 {row['data_source']}: {row['requests']}")
        
        with col3:
            st.subheader("响应时间")
            time_ranking = latest_performance[['data_source', 'avg_response_time']].sort_values('avg_response_time')
            for _, row in time_ranking.iterrows():
                st.write(f"🔹 {row['data_source']}: {row['avg_response_time']:.2f}s")
        
        # 性能趋势图
        st.subheader("性能趋势")
        
        # 按数据源和日期分组
        performance_pivot = performance_df.pivot_table(
            index='date', 
            columns='data_source', 
            values='success_rate',
            aggfunc='mean'
        ).reset_index()
        
        fig = go.Figure()
        
        for source in performance_pivot.columns[1:]:  # 跳过date列
            fig.add_trace(go.Scatter(
                x=performance_pivot['date'],
                y=performance_pivot[source],
                mode='lines+markers',
                name=source
            ))
        
        fig.update_layout(
            title="数据源成功率趋势",
            xaxis_title="日期",
            yaxis_title="成功率",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_detailed_reports(self, quality_df, performance_df):
        """渲染详细报告"""
        st.subheader("详细数据质量报告")
        
        if not quality_df.empty:
            st.dataframe(quality_df)
        else:
            st.info("暂无数据质量记录")
        
        st.subheader("详细数据源性能报告")
        
        if not performance_df.empty:
            st.dataframe(performance_df)
        else:
            st.info("暂无数据源性能记录")
    
    def render_stock_analysis(self, symbol):
        """渲染股票分析"""
        st.header(f"📊 {symbol} 分析")
        
        if self.fusion is None:
            st.error("融合系统未初始化，无法进行分析")
            return
        
        # 获取数据
        with st.spinner(f"获取 {symbol} 数据..."):
            try:
                data = self.fusion.get_stock_data(symbol, "6mo")
            except Exception as e:
                st.error(f"获取数据失败: {e}")
                data = None
        
        if data is None or data.empty:
            st.error(f"无法获取 {symbol} 的数据")
            return
        
        # 显示价格图表
        self.render_price_chart(symbol, data)
        
        # 进行分析
        with st.spinner("AI分析中..."):
            try:
                analysis_result = self.fusion.analyze_stock(symbol, data)
            except Exception as e:
                st.error(f"分析失败: {e}")
                analysis_result = {
                    "symbol": symbol,
                    "consensus_signal": "HOLD",
                    "consensus_confidence": 0.5,
                    "reasons": ["分析过程出现错误"]
                }
        
        # 显示分析结果
        self.render_analysis_results(analysis_result)
        
        st.markdown("---")
    
    def render_price_chart(self, symbol, data):
        """渲染价格图表"""
        try:
            if data is not None and not data.empty and hasattr(data, 'columns') and 'Close' in data.columns:
                fig = go.Figure()
                fig.add_trace(go.Candlestick(
                    x=data.index,
                    open=data['Open'],
                    high=data['High'],
                    low=data['Low'],
                    close=data['Close'],
                    name="价格"
                ))
                
                fig.update_layout(
                    title=f"{symbol} 价格走势",
                    height=400,
                    xaxis_rangeslider_visible=False
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("数据格式不支持图表显示")
        except Exception as e:
            st.error(f"图表渲染失败: {e}")
    
    def render_analysis_results(self, analysis_result):
        """渲染分析结果"""
        if not analysis_result or not isinstance(analysis_result, dict):
            st.error("分析结果格式错误")
            return
            
        st.subheader("🤖 融合分析结果")
        
        # 安全地获取分析结果
        consensus_signal = analysis_result.get("consensus_signal", "HOLD")
        consensus_confidence = analysis_result.get("consensus_confidence", 0.5)
        legacy_analysis = analysis_result.get("legacy_analysis")
        new_analysis = analysis_result.get("new_analysis")
        reasons = analysis_result.get("reasons", [])
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown('<div class="fusion-card consensus">', unsafe_allow_html=True)
            st.subheader("最终共识")
            if consensus_signal == "BUY":
                st.success(f"🎯 买入信号")
            elif consensus_signal == "SELL":
                st.error(f"🎯 卖出信号")
            else:
                st.info(f"🎯 持有信号")
            st.metric("置信度", f"{consensus_confidence:.1%}")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            if legacy_analysis and isinstance(legacy_analysis, dict):
                st.markdown('<div class="fusion-card legacy-system">', unsafe_allow_html=True)
                st.subheader("旧系统分析")
                signal = legacy_analysis.get('signal', 'N/A')
                confidence = legacy_analysis.get('confidence', 'N/A')
                st.write(f"信号: {signal}")
                st.write(f"置信度: {confidence}")
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="fusion-card error-card">', unsafe_allow_html=True)
                st.subheader("旧系统分析")
                st.write("无可用数据")
                st.markdown('</div>', unsafe_allow_html=True)
        
        with col3:
            if new_analysis and isinstance(new_analysis, dict):
                st.markdown('<div class="fusion-card new-system">', unsafe_allow_html=True)
                st.subheader("新系统分析")
                signal = new_analysis.get('signal', 'N/A')
                confidence = new_analysis.get('confidence', 'N/A')
                st.write(f"信号: {signal}")
                st.write(f"置信度: {confidence}")
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="fusion-card error-card">', unsafe_allow_html=True)
                st.subheader("新系统分析")
                st.write("无可用数据")
                st.markdown('</div>', unsafe_allow_html=True)
        
        # 显示分析理由
        if reasons and isinstance(reasons, list):
            with st.expander("📋 分析理由"):
                for reason in reasons:
                    if reason:  # 确保reason不是空字符串
                        st.write(f"• {reason}")
        
        # 显示详细数据
        with st.expander("🔍 详细数据"):
            st.json(analysis_result)
    
    def run(self):
        """运行应用 - 支持页面导航"""
        try:
            self.render_sidebar()
            
            # 页面路由
            selected_page = st.session_state.selected_page
            
            if selected_page == "🏠 系统概览":
                self.render_system_overview()
            elif selected_page == "📊 数据质量":
                self.render_data_quality_dashboard()
            elif selected_page == "🤖 股票分析":
                # 为每个股票渲染分析
                if st.session_state.selected_stocks:
                    for symbol in st.session_state.selected_stocks:
                        self.render_stock_analysis(symbol)
                else:
                    st.info("请在侧边栏添加要分析的股票代码")
                
        except Exception as e:
            st.error(f"系统错误: {str(e)}")
            st.info("请检查系统配置或刷新页面")

if __name__ == "__main__":
    app = FusionTradingApp()
    app.run()