# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
import sqlite3
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json
import os
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
import requests
import hashlib
import logging
from queue import Queue, Empty

class OrderType(Enum):
    """订单类型"""
    MARKET = "market"  # 市价单
    LIMIT = "limit"   # 限价单
    STOP = "stop"     # 止损单
    STOP_LIMIT = "stop_limit"  # 止损限价单

class OrderSide(Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"

class OrderStatus(Enum):
    """订单状态"""
    PENDING = "pending"      # 待提交
    SUBMITTED = "submitted" # 已提交
    FILLED = "filled"       # 已成交
    PARTIALLY_FILLED = "partially_filled"  # 部分成交
    CANCELLED = "cancelled" # 已取消
    REJECTED = "rejected"   # 已拒绝
    EXPIRED = "expired"     # 已过期

@dataclass
class Order:
    """订单数据结构"""
    order_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: int
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: int = 0
    filled_price: Optional[float] = None
    created_time: datetime = None
    updated_time: datetime = None
    broker: str = ""
    account: str = ""
    strategy: str = ""
    remarks: str = ""

@dataclass
class Trade:
    """成交数据结构"""
    trade_id: str
    order_id: str
    symbol: str
    side: OrderSide
    quantity: int
    price: float
    trade_time: datetime
    commission: float = 0.0
    tax: float = 0.0
    net_amount: float = 0.0

@dataclass
class Position:
    """持仓数据结构"""
    symbol: str
    quantity: int
    avg_cost: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    realized_pnl: float = 0.0
    today_buy_quantity: int = 0
    today_sell_quantity: int = 0

class TradingEngine:
    """交易引擎 - 负责订单管理、交易执行和仓位跟踪"""
    
    def __init__(self, config_path="config/trading_config.json"):
        self.config = self.load_config(config_path)
        self.broker_connections = {}
        self.orders = {}  # order_id -> Order
        self.trades = {}  # trade_id -> Trade
        self.positions = {}  # symbol -> Position
        self.order_queue = Queue()
        self.is_running = True
        self.trading_mode = "simulation"  # simulation, real
        
        # 初始化数据库
        self.db_path = "data/trading_engine.db"
        self.init_database()
        
        # 初始化券商连接
        self.init_broker_connections()
        
        # 启动订单处理线程
        self.start_order_processing_thread()
        
        # 启动仓位更新线程
        self.start_position_update_thread()
        
        # 加载历史数据
        self.load_historical_data()
        
        logging.info("交易引擎初始化完成")
    
    def load_config(self, config_path):
        """加载交易配置"""
        default_config = {
            "trading": {
                "default_broker": "simulation",
                "max_order_quantity": 100000,
                "min_order_quantity": 100,
                "price_precision": 2,
                "quantity_precision": 0
            },
            "brokers": {
                "simulation": {
                    "enabled": True,
                    "type": "simulation",
                    "commission_rate": 0.0003,  # 万分之三
                    "min_commission": 5.0,
                    "tax_rate": 0.001  # 千分之一
                },
                "huatai": {
                    "enabled": False,
                    "type": "real",
                    "api_key": "",
                    "secret_key": "",
                    "commission_rate": 0.00025,
                    "min_commission": 5.0,
                    "tax_rate": 0.001
                },
                "citic": {
                    "enabled": False,
                    "type": "real",
                    "api_key": "",
                    "secret_key": "",
                    "commission_rate": 0.00025,
                    "min_commission": 5.0,
                    "tax_rate": 0.001
                }
            },
            "risk_controls": {
                "max_position_value": 1000000,
                "max_single_position_ratio": 0.2,
                "daily_loss_limit": 0.05,
                "max_drawdown": 0.1
            },
            "execution": {
                "slippage_model": "proportional",  # proportional, fixed
                "slippage_rate": 0.001,  # 千分之一
                "execution_delay_ms": 100
            }
        }
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                self.deep_update(default_config, user_config)
        except Exception as e:
            logging.warning(f"加载交易配置失败，使用默认配置: {e}")
        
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
        
        # 创建订单表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                symbol TEXT,
                side TEXT,
                order_type TEXT,
                quantity INTEGER,
                price REAL,
                stop_price REAL,
                status TEXT,
                filled_quantity INTEGER,
                filled_price REAL,
                created_time DATETIME,
                updated_time DATETIME,
                broker TEXT,
                account TEXT,
                strategy TEXT,
                remarks TEXT
            )
        ''')
        
        # 创建成交表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                trade_id TEXT PRIMARY KEY,
                order_id TEXT,
                symbol TEXT,
                side TEXT,
                quantity INTEGER,
                price REAL,
                trade_time DATETIME,
                commission REAL,
                tax REAL,
                net_amount REAL,
                FOREIGN KEY (order_id) REFERENCES orders (order_id)
            )
        ''')
        
        # 创建持仓表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                symbol TEXT PRIMARY KEY,
                quantity INTEGER,
                avg_cost REAL,
                current_price REAL,
                market_value REAL,
                unrealized_pnl REAL,
                realized_pnl REAL,
                today_buy_quantity INTEGER,
                today_sell_quantity INTEGER,
                updated_time DATETIME
            )
        ''')
        
        # 创建资金表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS account (
                account_id TEXT PRIMARY KEY,
                total_assets REAL,
                available_cash REAL,
                frozen_cash REAL,
                market_value REAL,
                total_pnl REAL,
                today_pnl REAL,
                updated_time DATETIME
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # 初始化账户
        self.init_account()
    
    def init_account(self):
        """初始化账户"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO account 
            (account_id, total_assets, available_cash, frozen_cash, market_value, total_pnl, today_pnl, updated_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            "default_account",
            1000000.0,  # 初始资金100万
            1000000.0,
            0.0,
            0.0,
            0.0,
            0.0,
            datetime.now()
        ))
        
        conn.commit()
        conn.close()
    
    def init_broker_connections(self):
        """初始化券商连接"""
        for broker_name, broker_config in self.config["brokers"].items():
            if broker_config["enabled"]:
                try:
                    if broker_config["type"] == "simulation":
                        self.broker_connections[broker_name] = SimulationBroker(broker_config)
                    else:
                        # 实盘券商连接
                        self.broker_connections[broker_name] = RealBroker(broker_config)
                    
                    logging.info(f"券商连接初始化成功: {broker_name}")
                except Exception as e:
                    logging.error(f"券商连接初始化失败 {broker_name}: {e}")
    
    def start_order_processing_thread(self):
        """启动订单处理线程"""
        def order_processor():
            while self.is_running:
                try:
                    # 处理订单队列
                    order = self.order_queue.get(timeout=1)
                    self.process_order(order)
                    
                except Empty:
                    continue
                except Exception as e:
                    logging.error(f"订单处理错误: {e}")
                    time.sleep(0.1)
        
        thread = threading.Thread(target=order_processor, daemon=True)
        thread.start()
    
    def start_position_update_thread(self):
        """启动仓位更新线程"""
        def position_updater():
            while self.is_running:
                try:
                    self.update_positions()
                    time.sleep(5)  # 每5秒更新一次
                except Exception as e:
                    logging.error(f"仓位更新错误: {e}")
                    time.sleep(10)
        
        thread = threading.Thread(target=position_updater, daemon=True)
        thread.start()
    
    def load_historical_data(self):
        """加载历史数据"""
        try:
            # 加载订单
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 加载未完成订单
            cursor.execute('''
                SELECT * FROM orders WHERE status NOT IN (?, ?)
            ''', (OrderStatus.FILLED.value, OrderStatus.CANCELLED.value))
            
            for row in cursor.fetchall():
                order = self.row_to_order(row)
                self.orders[order.order_id] = order
            
            # 加载持仓
            cursor.execute('SELECT * FROM positions')
            for row in cursor.fetchall():
                position = Position(
                    symbol=row[0],
                    quantity=row[1],
                    avg_cost=row[2],
                    current_price=row[3],
                    market_value=row[4],
                    unrealized_pnl=row[5],
                    realized_pnl=row[6],
                    today_buy_quantity=row[7],
                    today_sell_quantity=row[8]
                )
                self.positions[position.symbol] = position
            
            conn.close()
            logging.info("历史数据加载完成")
            
        except Exception as e:
            logging.error(f"加载历史数据失败: {e}")
    
    def row_to_order(self, row):
        """数据库行转换为Order对象"""
        return Order(
            order_id=row[0],
            symbol=row[1],
            side=OrderSide(row[2]),
            order_type=OrderType(row[3]),
            quantity=row[4],
            price=row[5],
            stop_price=row[6],
            status=OrderStatus(row[7]),
            filled_quantity=row[8],
            filled_price=row[9],
            created_time=datetime.fromisoformat(row[10]) if row[10] else None,
            updated_time=datetime.fromisoformat(row[11]) if row[11] else None,
            broker=row[12],
            account=row[13],
            strategy=row[14],
            remarks=row[15]
        )
    
    def place_order(self, symbol: str, side: OrderSide, order_type: OrderType, 
                   quantity: int, price: Optional[float] = None, 
                   stop_price: Optional[float] = None, broker: str = None,
                   strategy: str = "", remarks: str = "") -> str:
        """下达订单"""
        try:
            # 验证订单参数
            self.validate_order(symbol, side, order_type, quantity, price, stop_price)
            
            # 生成订单ID
            order_id = self.generate_order_id()
            
            # 创建订单对象
            order = Order(
                order_id=order_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
                status=OrderStatus.PENDING,
                created_time=datetime.now(),
                updated_time=datetime.now(),
                broker=broker or self.config["trading"]["default_broker"],
                account="default_account",
                strategy=strategy,
                remarks=remarks
            )
            
            # 保存到数据库
            self.save_order(order)
            
            # 添加到订单字典
            self.orders[order_id] = order
            
            # 添加到处理队列
            self.order_queue.put(order)
            
            logging.info(f"订单已创建: {order_id} {symbol} {side.value} {quantity}@{price}")
            
            return order_id
            
        except Exception as e:
            logging.error(f"下单失败: {e}")
            raise e
    
    def validate_order(self, symbol: str, side: OrderSide, order_type: OrderType,
                      quantity: int, price: Optional[float], stop_price: Optional[float]):
        """验证订单参数"""
        # 检查数量
        if quantity <= 0:
            raise ValueError("订单数量必须大于0")
        
        if quantity > self.config["trading"]["max_order_quantity"]:
            raise ValueError(f"订单数量超过最大值 {self.config['trading']['max_order_quantity']}")
        
        if quantity < self.config["trading"]["min_order_quantity"]:
            raise ValueError(f"订单数量低于最小值 {self.config['trading']['min_order_quantity']}")
        
        # 检查价格
        if order_type in [OrderType.LIMIT, OrderType.STOP_LIMIT] and price is None:
            raise ValueError("限价单必须指定价格")
        
        if order_type in [OrderType.STOP, OrderType.STOP_LIMIT] and stop_price is None:
            raise ValueError("止损单必须指定止损价格")
        
        # 检查价格合理性
        if price is not None and price <= 0:
            raise ValueError("价格必须大于0")
        
        if stop_price is not None and stop_price <= 0:
            raise ValueError("止损价格必须大于0")
        
        # 检查持仓限制（对于卖出订单）
        if side == OrderSide.SELL:
            position = self.positions.get(symbol)
            if position is None or position.quantity < quantity:
                raise ValueError(f"持仓不足，当前持仓: {position.quantity if position else 0}")
    
    def generate_order_id(self) -> str:
        """生成订单ID"""
        timestamp = int(time.time() * 1000)
        random_part = np.random.randint(1000, 9999)
        return f"ORDER_{timestamp}_{random_part}"
    
    def save_order(self, order: Order):
        """保存订单到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO orders 
            (order_id, symbol, side, order_type, quantity, price, stop_price, status,
             filled_quantity, filled_price, created_time, updated_time, broker, account, strategy, remarks)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            order.order_id, order.symbol, order.side.value, order.order_type.value,
            order.quantity, order.price, order.stop_price, order.status.value,
            order.filled_quantity, order.filled_price, 
            order.created_time.isoformat() if order.created_time else None,
            order.updated_time.isoformat() if order.updated_time else None,
            order.broker, order.account, order.strategy, order.remarks
        ))
        
        conn.commit()
        conn.close()
    
    def process_order(self, order: Order):
        """处理订单"""
        try:
            # 更新订单状态为已提交
            order.status = OrderStatus.SUBMITTED
            order.updated_time = datetime.now()
            self.save_order(order)
            
            # 获取券商连接
            broker = self.broker_connections.get(order.broker)
            if broker is None:
                raise ValueError(f"未找到券商连接: {order.broker}")
            
            # 执行订单
            if order.order_type == OrderType.MARKET:
                self.execute_market_order(order, broker)
            elif order.order_type == OrderType.LIMIT:
                self.execute_limit_order(order, broker)
            elif order.order_type == OrderType.STOP:
                self.execute_stop_order(order, broker)
            elif order.order_type == OrderType.STOP_LIMIT:
                self.execute_stop_limit_order(order, broker)
            
            logging.info(f"订单处理完成: {order.order_id} 状态: {order.status.value}")
            
        except Exception as e:
            logging.error(f"订单处理失败 {order.order_id}: {e}")
            order.status = OrderStatus.REJECTED
            order.updated_time = datetime.now()
            order.remarks = f"处理失败: {str(e)}"
            self.save_order(order)
    
    def execute_market_order(self, order: Order, broker):
        """执行市价单"""
        # 获取当前市场价格
        current_price = self.get_current_price(order.symbol)
        
        # 应用滑点
        executed_price = self.apply_slippage(current_price, order.side, order.quantity)
        
        # 计算费用
        commission, tax = self.calculate_fees(executed_price, order.quantity, order.side)
        
        # 创建成交
        self.create_trade(order, order.quantity, executed_price, commission, tax)
        
        # 更新订单状态
        order.status = OrderStatus.FILLED
        order.filled_quantity = order.quantity
        order.filled_price = executed_price
        order.updated_time = datetime.now()
        self.save_order(order)
    
    def execute_limit_order(self, order: Order, broker):
        """执行限价单"""
        current_price = self.get_current_price(order.symbol)
        
        # 检查是否满足成交条件
        if (order.side == OrderSide.BUY and current_price <= order.price) or \
           (order.side == OrderSide.SELL and current_price >= order.price):
            
            # 应用滑点（限价单滑点较小）
            executed_price = order.price
            slippage = self.config["execution"]["slippage_rate"] * 0.5  # 限价单滑点减半
            if order.side == OrderSide.BUY:
                executed_price *= (1 + slippage)
            else:
                executed_price *= (1 - slippage)
            
            # 计算费用
            commission, tax = self.calculate_fees(executed_price, order.quantity, order.side)
            
            # 创建成交
            self.create_trade(order, order.quantity, executed_price, commission, tax)
            
            # 更新订单状态
            order.status = OrderStatus.FILLED
            order.filled_quantity = order.quantity
            order.filled_price = executed_price
        
        else:
            # 未成交，保持待成交状态
            order.status = OrderStatus.SUBMITTED
        
        order.updated_time = datetime.now()
        self.save_order(order)
    
    def execute_stop_order(self, order: Order, broker):
        """执行止损单"""
        current_price = self.get_current_price(order.symbol)
        
        # 检查是否触发止损
        if (order.side == OrderSide.BUY and current_price >= order.stop_price) or \
           (order.side == OrderSide.SELL and current_price <= order.stop_price):
            
            # 触发后转为市价单
            executed_price = self.apply_slippage(current_price, order.side, order.quantity)
            
            # 计算费用
            commission, tax = self.calculate_fees(executed_price, order.quantity, order.side)
            
            # 创建成交
            self.create_trade(order, order.quantity, executed_price, commission, tax)
            
            # 更新订单状态
            order.status = OrderStatus.FILLED
            order.filled_quantity = order.quantity
            order.filled_price = executed_price
        
        else:
            # 未触发，保持待触发状态
            order.status = OrderStatus.SUBMITTED
        
        order.updated_time = datetime.now()
        self.save_order(order)
    
    def execute_stop_limit_order(self, order: Order, broker):
        """执行止损限价单"""
        current_price = self.get_current_price(order.symbol)
        
        # 检查是否触发止损
        if (order.side == OrderSide.BUY and current_price >= order.stop_price) or \
           (order.side == OrderSide.SELL and current_price <= order.stop_price):
            
            # 触发后转为限价单
            if (order.side == OrderSide.BUY and current_price <= order.price) or \
               (order.side == OrderSide.SELL and current_price >= order.price):
                
                executed_price = order.price
                
                # 计算费用
                commission, tax = self.calculate_fees(executed_price, order.quantity, order.side)
                
                # 创建成交
                self.create_trade(order, order.quantity, executed_price, commission, tax)
                
                # 更新订单状态
                order.status = OrderStatus.FILLED
                order.filled_quantity = order.quantity
                order.filled_price = executed_price
            
            else:
                # 已触发但价格不满足，保持已触发状态
                order.status = OrderStatus.SUBMITTED
        
        else:
            # 未触发，保持待触发状态
            order.status = OrderStatus.SUBMITTED
        
        order.updated_time = datetime.now()
        self.save_order(order)
    
    def get_current_price(self, symbol: str) -> float:
        """获取当前价格"""
        # 模拟价格获取 - 实际应用中从市场数据模块获取
        price_map = {
            '000001': 13.25, '600036': 36.82, '300750': 185.60,
            '000858': 148.35, '601318': 48.36, '600519': 1685.42
        }
        
        base_price = price_map.get(symbol, 10.0)
        # 添加随机波动
        volatility = 0.02  # 2%
        change = np.random.normal(0, volatility)
        return base_price * (1 + change)
    
    def apply_slippage(self, price: float, side: OrderSide, quantity: int) -> float:
        """应用滑点"""
        slippage_model = self.config["execution"]["slippage_model"]
        slippage_rate = self.config["execution"]["slippage_rate"]
        
        if slippage_model == "proportional":
            slippage = price * slippage_rate
        else:  # fixed
            slippage = 0.01  # 固定1分钱
        
        # 根据订单方向调整滑点
        if side == OrderSide.BUY:
            return price + slippage
        else:  # SELL
            return price - slippage
    
    def calculate_fees(self, price: float, quantity: int, side: OrderSide) -> Tuple[float, float]:
        """计算交易费用"""
        broker_config = self.config["brokers"][self.config["trading"]["default_broker"]]
        
        # 佣金
        commission_rate = broker_config["commission_rate"]
        min_commission = broker_config["min_commission"]
        commission = price * quantity * commission_rate
        commission = max(commission, min_commission)
        
        # 印花税（仅卖出时收取）
        tax_rate = broker_config["tax_rate"] if side == OrderSide.SELL else 0.0
        tax = price * quantity * tax_rate
        
        return commission, tax
    
    def create_trade(self, order: Order, quantity: int, price: float, commission: float, tax: float):
        """创建成交记录"""
        trade_id = self.generate_trade_id()
        
        # 计算净金额
        if order.side == OrderSide.BUY:
            net_amount = -(price * quantity + commission + tax)
        else:  # SELL
            net_amount = price * quantity - commission - tax
        
        trade = Trade(
            trade_id=trade_id,
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=quantity,
            price=price,
            trade_time=datetime.now(),
            commission=commission,
            tax=tax,
            net_amount=net_amount
        )
        
        # 保存成交
        self.save_trade(trade)
        
        # 更新持仓
        self.update_position_from_trade(trade)
        
        # 更新账户资金
        self.update_account_from_trade(trade)
        
        self.trades[trade_id] = trade
        logging.info(f"成交创建: {trade_id} {order.symbol} {order.side.value} {quantity}@{price}")
    
    def generate_trade_id(self) -> str:
        """生成成交ID"""
        timestamp = int(time.time() * 1000)
        random_part = np.random.randint(1000, 9999)
        return f"TRADE_{timestamp}_{random_part}"
    
    def save_trade(self, trade: Trade):
        """保存成交到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO trades 
            (trade_id, order_id, symbol, side, quantity, price, trade_time, commission, tax, net_amount)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            trade.trade_id, trade.order_id, trade.symbol, trade.side.value,
            trade.quantity, trade.price, trade.trade_time.isoformat(),
            trade.commission, trade.tax, trade.net_amount
        ))
        
        conn.commit()
        conn.close()
    
    def update_position_from_trade(self, trade: Trade):
        """根据成交更新持仓"""
        symbol = trade.symbol
        current_position = self.positions.get(symbol)
        
        if current_position is None:
            # 新建持仓
            if trade.side == OrderSide.BUY:
                self.positions[symbol] = Position(
                    symbol=symbol,
                    quantity=trade.quantity,
                    avg_cost=trade.price,
                    current_price=trade.price,
                    market_value=trade.price * trade.quantity,
                    unrealized_pnl=0.0,
                    realized_pnl=0.0,
                    today_buy_quantity=trade.quantity,
                    today_sell_quantity=0
                )
            else:
                # 卖出但没有持仓，这不应该发生（已在验证中检查）
                return
        else:
            # 更新现有持仓
            if trade.side == OrderSide.BUY:
                # 买入：更新平均成本
                total_cost = current_position.avg_cost * current_position.quantity + trade.price * trade.quantity
                total_quantity = current_position.quantity + trade.quantity
                new_avg_cost = total_cost / total_quantity
                
                current_position.quantity = total_quantity
                current_position.avg_cost = new_avg_cost
                current_position.today_buy_quantity += trade.quantity
                
            else:  # SELL
                # 卖出：计算实现盈亏
                realized_pnl = (trade.price - current_position.avg_cost) * trade.quantity - trade.commission - trade.tax
                
                current_position.quantity -= trade.quantity
                current_position.realized_pnl += realized_pnl
                current_position.today_sell_quantity += trade.quantity
                
                # 如果持仓为0，移除该持仓
                if current_position.quantity == 0:
                    del self.positions[symbol]
                    return
        
        # 更新市值和浮动盈亏
        current_position.current_price = trade.price
        current_position.market_value = current_position.quantity * current_position.current_price
        current_position.unrealized_pnl = (current_position.current_price - current_position.avg_cost) * current_position.quantity
        
        # 保存持仓
        self.save_position(current_position)
    
    def save_position(self, position: Position):
        """保存持仓到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO positions 
            (symbol, quantity, avg_cost, current_price, market_value, unrealized_pnl, 
             realized_pnl, today_buy_quantity, today_sell_quantity, updated_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            position.symbol, position.quantity, position.avg_cost, position.current_price,
            position.market_value, position.unrealized_pnl, position.realized_pnl,
            position.today_buy_quantity, position.today_sell_quantity, datetime.now().isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def update_account_from_trade(self, trade: Trade):
        """根据成交更新账户资金"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM account WHERE account_id = ?', ("default_account",))
        row = cursor.fetchone()
        
        if row:
            available_cash = row[2] + trade.net_amount
            market_value = sum(pos.market_value for pos in self.positions.values())
            total_assets = available_cash + market_value
            
            cursor.execute('''
                UPDATE account SET
                total_assets = ?,
                available_cash = ?,
                market_value = ?,
                updated_time = ?
                WHERE account_id = ?
            ''', (total_assets, available_cash, market_value, datetime.now().isoformat(), "default_account"))
        
        conn.commit()
        conn.close()
    
    def update_positions(self):
        """更新持仓价格和盈亏"""
        for symbol, position in self.positions.items():
            current_price = self.get_current_price(symbol)
            position.current_price = current_price
            position.market_value = position.quantity * current_price
            position.unrealized_pnl = (current_price - position.avg_cost) * position.quantity
            
            self.save_position(position)
    
    def cancel_order(self, order_id: str) -> bool:
        """取消订单"""
        if order_id not in self.orders:
            return False
        
        order = self.orders[order_id]
        
        if order.status in [OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED]:
            return False
        
        order.status = OrderStatus.CANCELLED
        order.updated_time = datetime.now()
        self.save_order(order)
        
        logging.info(f"订单已取消: {order_id}")
        return True
    
    def get_order_status(self, order_id: str) -> Optional[Order]:
        """获取订单状态"""
        return self.orders.get(order_id)
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """获取持仓"""
        return self.positions.get(symbol)
    
    def get_all_positions(self) -> List[Position]:
        """获取所有持仓"""
        return list(self.positions.values())
    
    def get_account_info(self) -> Dict:
        """获取账户信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM account WHERE account_id = ?', ("default_account",))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                "account_id": row[0],
                "total_assets": row[1],
                "available_cash": row[2],
                "frozen_cash": row[3],
                "market_value": row[4],
                "total_pnl": row[5],
                "today_pnl": row[6],
                "updated_time": row[7]
            }
        
        return {}
    
    def get_trading_history(self, symbol: str = None, start_date: datetime = None, 
                           end_date: datetime = None) -> List[Trade]:
        """获取交易历史"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT * FROM trades WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        if start_date:
            query += " AND trade_time >= ?"
            params.append(start_date.isoformat())
        
        if end_date:
            query += " AND trade_time <= ?"
            params.append(end_date.isoformat())
        
        query += " ORDER BY trade_time DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        trades = []
        for row in rows:
            trade = Trade(
                trade_id=row[0],
                order_id=row[1],
                symbol=row[2],
                side=OrderSide(row[3]),
                quantity=row[4],
                price=row[5],
                trade_time=datetime.fromisoformat(row[6]),
                commission=row[7],
                tax=row[8],
                net_amount=row[9]
            )
            trades.append(trade)
        
        return trades
    
    def switch_trading_mode(self, mode: str):
        """切换交易模式"""
        if mode not in ["simulation", "real"]:
            raise ValueError("交易模式必须是 simulation 或 real")
        
        self.trading_mode = mode
        logging.info(f"交易模式已切换为: {mode}")
    
    def shutdown(self):
        """关闭交易引擎"""
        self.is_running = False
        logging.info("交易引擎已关闭")


class SimulationBroker:
    """模拟券商"""
    
    def __init__(self, config):
        self.config = config
        self.commission_rate = config["commission_rate"]
        self.min_commission = config["min_commission"]
        self.tax_rate = config["tax_rate"]
    
    def place_order(self, order: Order) -> bool:
        """模拟下单"""
        # 模拟下单延迟
        time.sleep(0.1)
        return True
    
    def cancel_order(self, order_id: str) -> bool:
        """模拟撤单"""
        time.sleep(0.05)
        return True
    
    def get_order_status(self, order_id: str) -> Dict:
        """模拟查询订单状态"""
        return {"status": "filled", "filled_quantity": 1000, "filled_price": 10.0}


class RealBroker:
    """实盘券商（基础类）"""
    
    def __init__(self, config):
        self.config = config
        self.api_key = config["api_key"]
        self.secret_key = config["secret_key"]
        self.commission_rate = config["commission_rate"]
        self.min_commission = config["min_commission"]
        self.tax_rate = config["tax_rate"]
    
    def place_order(self, order: Order) -> bool:
        """实盘下单"""
        # 这里集成真实券商API
        # 目前返回模拟结果
        return True
    
    def cancel_order(self, order_id: str) -> bool:
        """实盘撤单"""
        # 集成真实券商API
        return True
    
    def get_order_status(self, order_id: str) -> Dict:
        """实盘查询订单状态"""
        # 集成真实券商API
        return {"status": "filled", "filled_quantity": 1000, "filled_price": 10.0}