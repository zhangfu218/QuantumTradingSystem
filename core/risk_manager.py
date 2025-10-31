# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
import sqlite3
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import json
import os
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
import logging
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class RiskType(Enum):
    """风险类型"""
    MARKET_RISK = "market_risk"
    CREDIT_RISK = "credit_risk"
    LIQUIDITY_RISK = "liquidity_risk"
    OPERATIONAL_RISK = "operational_risk"
    CONCENTRATION_RISK = "concentration_risk"
    LEVERAGE_RISK = "leverage_risk"

@dataclass
class RiskMetric:
    """风险指标数据结构"""
    risk_type: RiskType
    metric_name: str
    current_value: float
    threshold: float
    risk_level: RiskLevel
    timestamp: datetime
    description: str

@dataclass
class RiskAlert:
    """风险警报数据结构"""
    alert_id: str
    risk_type: RiskType
    symbol: str
    severity: RiskLevel
    message: str
    current_value: float
    threshold: float
    timestamp: datetime
    acknowledged: bool = False
    action_taken: bool = False

@dataclass
class PositionRisk:
    """持仓风险数据结构"""
    symbol: str
    position_value: float
    var_95: float
    var_99: float
    expected_shortfall: float
    beta: float
    volatility: float
    max_drawdown: float
    concentration_ratio: float

class RiskManager:
    """风险管理器 - 负责实时风险监控、预警和控制"""
    
    def __init__(self, config_path="config/risk_config.json"):
        self.config = self.load_config(config_path)
        self.risk_metrics = {}
        self.active_alerts = {}
        self.position_risks = {}
        self.risk_history = []
        self.is_monitoring = True
        
        # 初始化数据库
        self.db_path = "data/risk_data.db"
        self.init_database()
        
        # 风险阈值
        self.risk_thresholds = self.setup_risk_thresholds()
        
        # 启动风险监控线程
        self.start_risk_monitoring_thread()
        
        # 启动警报清理线程
        self.start_alert_cleanup_thread()
        
        logging.info("风险管理器初始化完成")
    
    def load_config(self, config_path):
        """加载风险配置"""
        default_config = {
            "risk_monitoring": {
                "update_interval": 10,  # 秒
                "history_days": 30,
                "alert_retention_days": 7
            },
            "market_risk": {
                "var_confidence_level": 0.95,
                "max_daily_loss_ratio": 0.03,
                "max_position_ratio": 0.2,
                "volatility_threshold": 0.5
            },
            "liquidity_risk": {
                "min_liquidity_ratio": 0.1,
                "max_turnover_ratio": 0.3,
                "position_liquidation_days": 3
            },
            "concentration_risk": {
                "max_single_position_ratio": 0.2,
                "max_sector_concentration": 0.4,
                "max_industry_concentration": 0.3
            },
            "leverage_risk": {
                "max_leverage_ratio": 2.0,
                "margin_call_ratio": 1.5,
                "liquidation_ratio": 1.2
            },
            "operational_risk": {
                "max_order_failure_rate": 0.05,
                "max_system_downtime_minutes": 30,
                "data_quality_threshold": 0.95
            },
            "alert_settings": {
                "enable_email_alerts": False,
                "enable_sms_alerts": False,
                "auto_risk_control": True
            }
        }
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                self.deep_update(default_config, user_config)
        except Exception as e:
            logging.warning(f"加载风险配置失败，使用默认配置: {e}")
        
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
        
        # 创建风险指标表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                risk_type TEXT,
                metric_name TEXT,
                current_value REAL,
                threshold REAL,
                risk_level TEXT,
                timestamp DATETIME,
                description TEXT
            )
        ''')
        
        # 创建风险警报表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_alerts (
                alert_id TEXT PRIMARY KEY,
                risk_type TEXT,
                symbol TEXT,
                severity TEXT,
                message TEXT,
                current_value REAL,
                threshold REAL,
                timestamp DATETIME,
                acknowledged BOOLEAN,
                action_taken BOOLEAN
            )
        ''')
        
        # 创建持仓风险表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS position_risks (
                symbol TEXT,
                timestamp DATETIME,
                position_value REAL,
                var_95 REAL,
                var_99 REAL,
                expected_shortfall REAL,
                beta REAL,
                volatility REAL,
                max_drawdown REAL,
                concentration_ratio REAL,
                PRIMARY KEY (symbol, timestamp)
            )
        ''')
        
        # 创建风险历史表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_history (
                timestamp DATETIME,
                portfolio_var_95 REAL,
                portfolio_var_99 REAL,
                max_drawdown REAL,
                volatility REAL,
                sharpe_ratio REAL,
                beta REAL,
                concentration_index REAL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def setup_risk_thresholds(self):
        """设置风险阈值"""
        return {
            # 市场风险阈值
            "portfolio_var_95": self.config["market_risk"]["max_daily_loss_ratio"],
            "portfolio_var_99": self.config["market_risk"]["max_daily_loss_ratio"] * 1.5,
            "position_var_95": self.config["market_risk"]["max_daily_loss_ratio"] * 2,
            "volatility": self.config["market_risk"]["volatility_threshold"],
            
            # 流动性风险阈值
            "liquidity_ratio": self.config["liquidity_risk"]["min_liquidity_ratio"],
            "turnover_ratio": self.config["liquidity_risk"]["max_turnover_ratio"],
            
            # 集中度风险阈值
            "single_position_ratio": self.config["concentration_risk"]["max_single_position_ratio"],
            "sector_concentration": self.config["concentration_risk"]["max_sector_concentration"],
            "industry_concentration": self.config["concentration_risk"]["max_industry_concentration"],
            
            # 杠杆风险阈值
            "leverage_ratio": self.config["leverage_risk"]["max_leverage_ratio"],
            "margin_call_ratio": self.config["leverage_risk"]["margin_call_ratio"],
            
            # 操作风险阈值
            "order_failure_rate": self.config["operational_risk"]["max_order_failure_rate"],
            "system_downtime": self.config["operational_risk"]["max_system_downtime_minutes"],
            "data_quality": self.config["operational_risk"]["data_quality_threshold"]
        }
    
    def start_risk_monitoring_thread(self):
        """启动风险监控线程"""
        def risk_monitor():
            while self.is_monitoring:
                try:
                    self.update_all_risk_metrics()
                    time.sleep(self.config["risk_monitoring"]["update_interval"])
                except Exception as e:
                    logging.error(f"风险监控错误: {e}")
                    time.sleep(10)
        
        thread = threading.Thread(target=risk_monitor, daemon=True)
        thread.start()
    
    def start_alert_cleanup_thread(self):
        """启动警报清理线程"""
        def alert_cleanup():
            while self.is_monitoring:
                try:
                    self.cleanup_old_alerts()
                    time.sleep(3600)  # 每小时清理一次
                except Exception as e:
                    logging.error(f"警报清理错误: {e}")
                    time.sleep(1800)
        
        thread = threading.Thread(target=alert_cleanup, daemon=True)
        thread.start()
    
    def update_all_risk_metrics(self):
        """更新所有风险指标"""
        try:
            # 获取当前市场数据和持仓
            market_data = self.get_market_data()
            positions = self.get_current_positions()
            portfolio_value = self.get_portfolio_value()
            
            # 计算各类风险
            self.calculate_market_risk(positions, market_data, portfolio_value)
            self.calculate_liquidity_risk(positions, market_data)
            self.calculate_concentration_risk(positions, portfolio_value)
            self.calculate_leverage_risk()
            self.calculate_operational_risk()
            
            # 保存风险历史
            self.save_risk_history()
            
            logging.debug("风险指标更新完成")
            
        except Exception as e:
            logging.error(f"更新风险指标失败: {e}")
    
    def calculate_market_risk(self, positions: Dict, market_data: Dict, portfolio_value: float):
        """计算市场风险"""
        try:
            # 计算组合VaR
            portfolio_returns = self.get_portfolio_returns(positions, market_data)
            
            if len(portfolio_returns) > 0:
                var_95 = self.calculate_var(portfolio_returns, 0.95)
                var_99 = self.calculate_var(portfolio_returns, 0.99)
                expected_shortfall = self.calculate_expected_shortfall(portfolio_returns, 0.95)
                
                # 创建风险指标
                self.create_risk_metric(
                    RiskType.MARKET_RISK,
                    "portfolio_var_95",
                    var_95,
                    self.risk_thresholds["portfolio_var_95"],
                    "组合95%置信度VaR"
                )
                
                self.create_risk_metric(
                    RiskType.MARKET_RISK,
                    "portfolio_var_99",
                    var_99,
                    self.risk_thresholds["portfolio_var_99"],
                    "组合99%置信度VaR"
                )
                
                self.create_risk_metric(
                    RiskType.MARKET_RISK,
                    "expected_shortfall",
                    expected_shortfall,
                    self.risk_thresholds["portfolio_var_95"] * 1.2,
                    "组合预期亏损"
                )
            
            # 计算波动率
            volatility = self.calculate_portfolio_volatility(portfolio_returns)
            self.create_risk_metric(
                RiskType.MARKET_RISK,
                "portfolio_volatility",
                volatility,
                self.risk_thresholds["volatility"],
                "组合波动率"
            )
            
            # 计算最大回撤
            max_drawdown = self.calculate_max_drawdown(portfolio_returns)
            self.create_risk_metric(
                RiskType.MARKET_RISK,
                "max_drawdown",
                max_drawdown,
                0.15,  # 15%最大回撤阈值
                "组合最大回撤"
            )
            
        except Exception as e:
            logging.error(f"计算市场风险失败: {e}")
    
    def calculate_liquidity_risk(self, positions: Dict, market_data: Dict):
        """计算流动性风险"""
        try:
            portfolio_value = self.get_portfolio_value()
            available_cash = self.get_available_cash()
            
            # 计算流动性比率
            liquidity_ratio = available_cash / portfolio_value if portfolio_value > 0 else 1.0
            self.create_risk_metric(
                RiskType.LIQUIDITY_RISK,
                "liquidity_ratio",
                liquidity_ratio,
                self.risk_thresholds["liquidity_ratio"],
                "流动性比率"
            )
            
            # 计算换手率限制
            total_turnover = self.get_daily_turnover()
            avg_daily_turnover = self.get_avg_daily_turnover()
            
            if avg_daily_turnover > 0:
                turnover_ratio = total_turnover / avg_daily_turnover
                self.create_risk_metric(
                    RiskType.LIQUIDITY_RISK,
                    "turnover_ratio",
                    turnover_ratio,
                    self.risk_thresholds["turnover_ratio"],
                    "换手率比率"
                )
            
            # 检查个股流动性
            for symbol, position in positions.items():
                if position.quantity > 0:
                    stock_liquidity = self.assess_stock_liquidity(symbol, market_data)
                    if stock_liquidity < self.risk_thresholds["liquidity_ratio"]:
                        self.create_risk_alert(
                            RiskType.LIQUIDITY_RISK,
                            symbol,
                            RiskLevel.MEDIUM,
                            f"{symbol} 流动性不足",
                            stock_liquidity,
                            self.risk_thresholds["liquidity_ratio"]
                        )
            
        except Exception as e:
            logging.error(f"计算流动性风险失败: {e}")
    
    def calculate_concentration_risk(self, positions: Dict, portfolio_value: float):
        """计算集中度风险"""
        try:
            if portfolio_value <= 0:
                return
            
            # 计算单一持仓集中度
            for symbol, position in positions.items():
                position_ratio = position.market_value / portfolio_value
                
                self.create_risk_metric(
                    RiskType.CONCENTRATION_RISK,
                    f"position_concentration_{symbol}",
                    position_ratio,
                    self.risk_thresholds["single_position_ratio"],
                    f"{symbol}持仓集中度"
                )
                
                if position_ratio > self.risk_thresholds["single_position_ratio"]:
                    self.create_risk_alert(
                        RiskType.CONCENTRATION_RISK,
                        symbol,
                        RiskLevel.HIGH,
                        f"{symbol}持仓集中度过高",
                        position_ratio,
                        self.risk_thresholds["single_position_ratio"]
                    )
            
            # 计算行业集中度
            sector_concentration = self.calculate_sector_concentration(positions)
            self.create_risk_metric(
                RiskType.CONCENTRATION_RISK,
                "sector_concentration",
                sector_concentration,
                self.risk_thresholds["sector_concentration"],
                "行业集中度"
            )
            
            # 计算前三大持仓集中度
            top3_concentration = self.calculate_top_n_concentration(positions, portfolio_value, 3)
            self.create_risk_metric(
                RiskType.CONCENTRATION_RISK,
                "top3_concentration",
                top3_concentration,
                0.5,  # 50%阈值
                "前三大持仓集中度"
            )
            
        except Exception as e:
            logging.error(f"计算集中度风险失败: {e}")
    
    def calculate_leverage_risk(self):
        """计算杠杆风险"""
        try:
            portfolio_value = self.get_portfolio_value()
            total_assets = self.get_total_assets()
            
            if total_assets > 0:
                # 计算杠杆比率
                leverage_ratio = portfolio_value / total_assets
                self.create_risk_metric(
                    RiskType.LEVERAGE_RISK,
                    "leverage_ratio",
                    leverage_ratio,
                    self.risk_thresholds["leverage_ratio"],
                    "杠杆比率"
                )
                
                if leverage_ratio > self.risk_thresholds["leverage_ratio"]:
                    self.create_risk_alert(
                        RiskType.LEVERAGE_RISK,
                        "PORTFOLIO",
                        RiskLevel.HIGH,
                        "杠杆比率过高",
                        leverage_ratio,
                        self.risk_thresholds["leverage_ratio"]
                    )
            
            # 检查保证金水平
            margin_ratio = self.calculate_margin_ratio()
            if margin_ratio < self.risk_thresholds["margin_call_ratio"]:
                alert_level = RiskLevel.CRITICAL if margin_ratio < self.risk_thresholds["liquidation_ratio"] else RiskLevel.HIGH
                self.create_risk_alert(
                    RiskType.LEVERAGE_RISK,
                    "MARGIN",
                    alert_level,
                    f"保证金水平告急: {margin_ratio:.2f}",
                    margin_ratio,
                    self.risk_thresholds["margin_call_ratio"]
                )
            
        except Exception as e:
            logging.error(f"计算杠杆风险失败: {e}")
    
    def calculate_operational_risk(self):
        """计算操作风险"""
        try:
            # 计算订单失败率
            failure_rate = self.calculate_order_failure_rate()
            self.create_risk_metric(
                RiskType.OPERATIONAL_RISK,
                "order_failure_rate",
                failure_rate,
                self.risk_thresholds["order_failure_rate"],
                "订单失败率"
            )
            
            if failure_rate > self.risk_thresholds["order_failure_rate"]:
                self.create_risk_alert(
                    RiskType.OPERATIONAL_RISK,
                    "TRADING",
                    RiskLevel.MEDIUM,
                    "订单失败率过高",
                    failure_rate,
                    self.risk_thresholds["order_failure_rate"]
                )
            
            # 检查系统运行时间
            system_uptime = self.get_system_uptime()
            if system_uptime < (1 - self.config["operational_risk"]["max_system_downtime_minutes"] / (24 * 60)):
                self.create_risk_alert(
                    RiskType.OPERATIONAL_RISK,
                    "SYSTEM",
                    RiskLevel.HIGH,
                    "系统运行时间异常",
                    system_uptime,
                    0.98  # 98%正常运行时间
                )
            
            # 检查数据质量
            data_quality = self.assess_data_quality()
            self.create_risk_metric(
                RiskType.OPERATIONAL_RISK,
                "data_quality",
                data_quality,
                self.risk_thresholds["data_quality"],
                "数据质量评分"
            )
            
        except Exception as e:
            logging.error(f"计算操作风险失败: {e}")
    
    def get_portfolio_returns(self, positions: Dict, market_data: Dict, days: int = 30) -> List[float]:
        """获取组合收益率序列"""
        try:
            # 模拟组合收益率计算
            # 实际应用中应从历史数据计算
            returns = []
            for _ in range(days):
                daily_return = np.random.normal(0, 0.02)  # 2%日波动率
                returns.append(daily_return)
            
            return returns
            
        except Exception as e:
            logging.error(f"获取组合收益率失败: {e}")
            return []
    
    def calculate_var(self, returns: List[float], confidence_level: float) -> float:
        """计算在险价值(VaR)"""
        if len(returns) == 0:
            return 0.0
        
        return np.percentile(returns, (1 - confidence_level) * 100)
    
    def calculate_expected_shortfall(self, returns: List[float], confidence_level: float) -> float:
        """计算预期亏损(ES)"""
        if len(returns) == 0:
            return 0.0
        
        var = self.calculate_var(returns, confidence_level)
        tail_returns = [r for r in returns if r <= var]
        
        if len(tail_returns) == 0:
            return var
        
        return np.mean(tail_returns)
    
    def calculate_portfolio_volatility(self, returns: List[float]) -> float:
        """计算组合波动率"""
        if len(returns) == 0:
            return 0.0
        
        return np.std(returns) * np.sqrt(252)  # 年化波动率
    
    def calculate_max_drawdown(self, returns: List[float]) -> float:
        """计算最大回撤"""
        if len(returns) == 0:
            return 0.0
        
        cumulative_returns = np.cumprod(1 + np.array(returns))
        peak = np.maximum.accumulate(cumulative_returns)
        drawdown = (peak - cumulative_returns) / peak
        
        return np.max(drawdown) if len(drawdown) > 0 else 0.0
    
    def assess_stock_liquidity(self, symbol: str, market_data: Dict) -> float:
        """评估个股流动性"""
        try:
            # 模拟流动性评估
            # 实际应用中应考虑成交量、买卖价差、冲击成本等
            base_liquidity = 0.8  # 基础流动性
            volume_factor = np.random.uniform(0.5, 1.0)  # 成交量因子
            spread_factor = np.random.uniform(0.7, 1.0)  # 价差因子
            
            return base_liquidity * volume_factor * spread_factor
            
        except Exception as e:
            logging.error(f"评估{symbol}流动性失败: {e}")
            return 0.5
    
    def calculate_sector_concentration(self, positions: Dict) -> float:
        """计算行业集中度"""
        try:
            # 模拟行业集中度计算
            # 实际应用中需要真实的行业分类数据
            sector_weights = {}
            total_value = sum(position.market_value for position in positions.values())
            
            if total_value == 0:
                return 0.0
            
            # 模拟行业分配
            sectors = ["科技", "金融", "消费", "医药", "工业", "能源"]
            for symbol, position in positions.items():
                sector = np.random.choice(sectors)  # 随机分配行业
                sector_weights[sector] = sector_weights.get(sector, 0) + position.market_value
            
            # 计算赫芬达尔指数
            hhi = sum((weight / total_value) ** 2 for weight in sector_weights.values())
            return hhi
            
        except Exception as e:
            logging.error(f"计算行业集中度失败: {e}")
            return 0.0
    
    def calculate_top_n_concentration(self, positions: Dict, portfolio_value: float, n: int) -> float:
        """计算前N大持仓集中度"""
        if portfolio_value == 0:
            return 0.0
        
        position_values = [position.market_value for position in positions.values()]
        top_n_values = sorted(position_values, reverse=True)[:n]
        
        return sum(top_n_values) / portfolio_value
    
    def calculate_margin_ratio(self) -> float:
        """计算保证金比率"""
        # 模拟保证金计算
        # 实际应用中应从券商获取实时保证金数据
        return np.random.uniform(1.8, 3.0)
    
    def calculate_order_failure_rate(self) -> float:
        """计算订单失败率"""
        # 模拟订单失败率计算
        return np.random.uniform(0.01, 0.08)
    
    def get_system_uptime(self) -> float:
        """获取系统运行时间比率"""
        # 模拟系统运行时间
        return np.random.uniform(0.95, 0.999)
    
    def assess_data_quality(self) -> float:
        """评估数据质量"""
        # 模拟数据质量评估
        return np.random.uniform(0.9, 0.99)
    
    def create_risk_metric(self, risk_type: RiskType, metric_name: str, 
                          current_value: float, threshold: float, description: str):
        """创建风险指标"""
        # 评估风险等级
        risk_level = self.assess_risk_level(current_value, threshold)
        
        metric = RiskMetric(
            risk_type=risk_type,
            metric_name=metric_name,
            current_value=current_value,
            threshold=threshold,
            risk_level=risk_level,
            timestamp=datetime.now(),
            description=description
        )
        
        # 保存到内存
        key = f"{risk_type.value}_{metric_name}"
        self.risk_metrics[key] = metric
        
        # 保存到数据库
        self.save_risk_metric(metric)
        
        # 如果风险等级高，创建警报
        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            self.create_risk_alert(
                risk_type,
                metric_name,
                risk_level,
                f"{description} 超出阈值: {current_value:.4f} > {threshold:.4f}",
                current_value,
                threshold
            )
    
    def assess_risk_level(self, current_value: float, threshold: float) -> RiskLevel:
        """评估风险等级"""
        ratio = abs(current_value) / abs(threshold) if threshold != 0 else 0
        
        if ratio >= 2.0:
            return RiskLevel.CRITICAL
        elif ratio >= 1.5:
            return RiskLevel.HIGH
        elif ratio >= 1.0:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def create_risk_alert(self, risk_type: RiskType, symbol: str, severity: RiskLevel,
                         message: str, current_value: float, threshold: float):
        """创建风险警报"""
        alert_id = f"ALERT_{int(time.time())}_{np.random.randint(1000, 9999)}"
        
        alert = RiskAlert(
            alert_id=alert_id,
            risk_type=risk_type,
            symbol=symbol,
            severity=severity,
            message=message,
            current_value=current_value,
            threshold=threshold,
            timestamp=datetime.now()
        )
        
        # 保存到内存
        self.active_alerts[alert_id] = alert
        
        # 保存到数据库
        self.save_risk_alert(alert)
        
        # 触发风险控制动作
        if self.config["alert_settings"]["auto_risk_control"]:
            self.trigger_risk_control_action(alert)
        
        logging.warning(f"风险警报: {severity.value} - {message}")
        
        return alert_id
    
    def trigger_risk_control_action(self, alert: RiskAlert):
        """触发风险控制动作"""
        try:
            if alert.severity == RiskLevel.CRITICAL:
                # 紧急风险控制
                self.emergency_risk_control(alert)
            elif alert.severity == RiskLevel.HIGH:
                # 高风险控制
                self.high_risk_control(alert)
            elif alert.severity == RiskLevel.MEDIUM:
                # 中等风险警告
                self.medium_risk_warning(alert)
            
            alert.action_taken = True
            self.save_risk_alert(alert)
            
        except Exception as e:
            logging.error(f"风险控制动作执行失败: {e}")
    
    def emergency_risk_control(self, alert: RiskAlert):
        """紧急风险控制"""
        logging.critical(f"执行紧急风险控制: {alert.message}")
        
        # 自动平仓高风险头寸
        if alert.risk_type in [RiskType.MARKET_RISK, RiskType.LEVERAGE_RISK]:
            self.auto_liquidate_risky_positions()
        
        # 暂停交易
        self.suspend_trading()
        
        # 发送紧急通知
        self.send_emergency_notification(alert)
    
    def high_risk_control(self, alert: RiskAlert):
        """高风险控制"""
        logging.warning(f"执行高风险控制: {alert.message}")
        
        # 减少高风险头寸
        if alert.risk_type == RiskType.CONCENTRATION_RISK and alert.symbol != "PORTFOLIO":
            self.reduce_position(alert.symbol, 0.5)  # 减仓50%
        
        # 调整仓位限制
        elif alert.risk_type == RiskType.MARKET_RISK:
            self.adjust_position_limits(0.8)  # 降低仓位限制至80%
    
    def medium_risk_warning(self, alert: RiskAlert):
        """中等风险警告"""
        logging.info(f"中等风险警告: {alert.message}")
        # 主要记录和监控，不采取自动动作
    
    def auto_liquidate_risky_positions(self):
        """自动平仓高风险头寸"""
        logging.info("执行自动平仓高风险头寸")
        # 实际应用中会调用交易引擎平仓
    
    def suspend_trading(self):
        """暂停交易"""
        logging.info("交易暂停")
        # 实际应用中会暂停所有交易活动
    
    def reduce_position(self, symbol: str, ratio: float):
        """减少持仓"""
        logging.info(f"减少{symbol}持仓{ratio:.1%}")
        # 实际应用中会调用交易引擎减仓
    
    def adjust_position_limits(self, new_limit_ratio: float):
        """调整仓位限制"""
        logging.info(f"调整仓位限制至{new_limit_ratio:.1%}")
        # 实际应用中会更新仓位限制配置
    
    def send_emergency_notification(self, alert: RiskAlert):
        """发送紧急通知"""
        logging.info(f"发送紧急通知: {alert.message}")
        # 实际应用中会发送邮件、短信等通知
    
    def save_risk_metric(self, metric: RiskMetric):
        """保存风险指标到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO risk_metrics 
            (risk_type, metric_name, current_value, threshold, risk_level, timestamp, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            metric.risk_type.value,
            metric.metric_name,
            metric.current_value,
            metric.threshold,
            metric.risk_level.value,
            metric.timestamp.isoformat(),
            metric.description
        ))
        
        conn.commit()
        conn.close()
    
    def save_risk_alert(self, alert: RiskAlert):
        """保存风险警报到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO risk_alerts 
            (alert_id, risk_type, symbol, severity, message, current_value, threshold, 
             timestamp, acknowledged, action_taken)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            alert.alert_id,
            alert.risk_type.value,
            alert.symbol,
            alert.severity.value,
            alert.message,
            alert.current_value,
            alert.threshold,
            alert.timestamp.isoformat(),
            alert.acknowledged,
            alert.action_taken
        ))
        
        conn.commit()
        conn.close()
    
    def save_risk_history(self):
        """保存风险历史"""
        try:
            # 计算组合风险指标
            portfolio_metrics = self.calculate_portfolio_risk_metrics()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO risk_history 
                (timestamp, portfolio_var_95, portfolio_var_99, max_drawdown, 
                 volatility, sharpe_ratio, beta, concentration_index)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().isoformat(),
                portfolio_metrics.get("var_95", 0),
                portfolio_metrics.get("var_99", 0),
                portfolio_metrics.get("max_drawdown", 0),
                portfolio_metrics.get("volatility", 0),
                portfolio_metrics.get("sharpe_ratio", 0),
                portfolio_metrics.get("beta", 0),
                portfolio_metrics.get("concentration_index", 0)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logging.error(f"保存风险历史失败: {e}")
    
    def calculate_portfolio_risk_metrics(self) -> Dict[str, float]:
        """计算组合风险指标"""
        # 模拟组合风险指标计算
        return {
            "var_95": np.random.uniform(0.01, 0.05),
            "var_99": np.random.uniform(0.02, 0.08),
            "max_drawdown": np.random.uniform(0.05, 0.15),
            "volatility": np.random.uniform(0.1, 0.3),
            "sharpe_ratio": np.random.uniform(0.5, 2.0),
            "beta": np.random.uniform(0.8, 1.2),
            "concentration_index": np.random.uniform(0.1, 0.4)
        }
    
    def cleanup_old_alerts(self):
        """清理旧警报"""
        try:
            retention_days = self.config["risk_monitoring"]["alert_retention_days"]
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 删除旧警报
            cursor.execute('DELETE FROM risk_alerts WHERE timestamp < ?', (cutoff_date.isoformat(),))
            
            # 删除旧风险指标
            cursor.execute('DELETE FROM risk_metrics WHERE timestamp < ?', (cutoff_date.isoformat(),))
            
            conn.commit()
            conn.close()
            
            # 清理内存中的旧警报
            expired_alerts = []
            for alert_id, alert in self.active_alerts.items():
                if alert.timestamp < cutoff_date:
                    expired_alerts.append(alert_id)
            
            for alert_id in expired_alerts:
                del self.active_alerts[alert_id]
            
            if expired_alerts:
                logging.info(f"清理了 {len(expired_alerts)} 个过期警报")
                
        except Exception as e:
            logging.error(f"清理旧警报失败: {e}")
    
    def get_market_data(self) -> Dict:
        """获取市场数据（模拟）"""
        # 实际应用中从数据管理器获取
        return {}
    
    def get_current_positions(self) -> Dict:
        """获取当前持仓（模拟）"""
        # 实际应用中从交易引擎获取
        positions = {}
        symbols = ['000001', '600036', '300750', '000858', '601318']
        
        for symbol in symbols:
            positions[symbol] = type('Position', (), {
                'symbol': symbol,
                'quantity': np.random.randint(100, 10000),
                'market_value': np.random.uniform(10000, 500000),
                'avg_cost': np.random.uniform(10, 200)
            })()
        
        return positions
    
    def get_portfolio_value(self) -> float:
        """获取组合价值（模拟）"""
        return np.random.uniform(500000, 2000000)
    
    def get_total_assets(self) -> float:
        """获取总资产（模拟）"""
        return np.random.uniform(800000, 1500000)
    
    def get_available_cash(self) -> float:
        """获取可用资金（模拟）"""
        return np.random.uniform(100000, 300000)
    
    def get_daily_turnover(self) -> float:
        """获取日成交额（模拟）"""
        return np.random.uniform(50000, 200000)
    
    def get_avg_daily_turnover(self) -> float:
        """获取平均日成交额（模拟）"""
        return np.random.uniform(80000, 150000)
    
    def get_risk_report(self) -> Dict[str, Any]:
        """获取风险报告"""
        return {
            "timestamp": datetime.now(),
            "portfolio_risk_metrics": self.calculate_portfolio_risk_metrics(),
            "active_alerts": len(self.active_alerts),
            "high_risk_alerts": len([a for a in self.active_alerts.values() 
                                   if a.severity in [RiskLevel.HIGH, RiskLevel.CRITICAL]]),
            "risk_metrics_summary": {
                metric_name: {
                    "current_value": metric.current_value,
                    "threshold": metric.threshold,
                    "risk_level": metric.risk_level.value
                }
                for metric_name, metric in self.risk_metrics.items()
            }
        }
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """确认警报"""
        if alert_id in self.active_alerts:
            self.active_alerts[alert_id].acknowledged = True
            self.save_risk_alert(self.active_alerts[alert_id])
            return True
        return False
    
    def shutdown(self):
        """关闭风险管理器"""
        self.is_monitoring = False
        logging.info("风险管理器已关闭")