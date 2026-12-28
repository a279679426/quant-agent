import backtrader as bt
import os
import numpy as np
from datetime import datetime


class BaseStrategy(bt.Strategy):
    """策略基类，包含通用规则和日志记录功能"""
    params = (
        ('max_positions', 30),        # 最大持股数
        ('rebalance_days', 1),        # 调仓周期（天数）
        ('check_suspension', False),   # 是否检查停牌（5天无交易数据）
        ('min_volume_ratio', None),    # 最小成交量比例
        ('purchase_mode', 'equal'),   # 购买模式: 'equal'(等比例), 'market_cap'(市值赋权), 'custom'(用户权重)
        ('weight_dict', {}),          # 用户自定义权重字典 {code: weight}
    )
    def __init__(self):
        super().__init__()
        self.day_count = 0
        self.position_records = {}  # 记录每只股票的持仓信息
        self.log_file = None  # 日志文件句柄
        self.records = []  # 记录每个交易日的状态
        # self._init_log_file()
    
    def _init_log_file(self):
        """初始化日志文件"""
        try:
            # 获取策略类名
            strategy_name = self.__class__.__name__
            # 生成时间戳
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # 创建日志文件名
            log_filename = f"{strategy_name}_{timestamp}.txt"
            # 确保logs目录存在
            log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
            os.makedirs(log_dir, exist_ok=True)
            # 创建日志文件路径
            log_path = os.path.join(log_dir, log_filename)
            # 打开日志文件
            self.log_file = open(log_path, 'w', encoding='utf-8')
            self.log(f"策略 {strategy_name} 开始运行")
        except Exception as e:
            # 如果日志文件创建失败，设置为None
            self.log_file = None
            print(f"警告：无法创建日志文件: {e}")
    
    def next(self):
        """每个交易日执行"""
        self.day_count += 1
        
        # 记录当日状态
        self._record_timepoint_status()
        
        # 定期调仓（包括第一天）
        if self.day_count % self.p.rebalance_days == 0:
            self.rebalance()

    def stop(self):
        """策略结束时调用"""
        self.log("策略运行结束")
        if self.log_file:
            self.log_file.close()
            self.log_file = None
    def _record_timepoint_status(self):
        """记录每个交易时点的状态"""
        # 获取当前日期
        current_date = self.data.datetime.date(0)
        
        # 获取总资产和现金
        total_asset = self.broker.getvalue()
        cash = self.broker.get_cash()
        
        # # 记录持仓信息
        # holdings = []
        # for data in self.datas:
        #     code = data.name
        #     position = self.getposition(data)
        #     if position.size > 0:
        #         close = data.close[0]
        #         market_value = position.size * close
        #         # 获取购买量（如果在position_records中有记录）
        #         purchase_size = self.position_records.get(code, {}).get('size', 0)
                
        #         holdings.append({
        #             'code': code,
        #             'market_value': market_value,
        #             'close': close,
        #             'purchase_size': purchase_size
        #         })
        
        # 构建当前时点记录
        cur_record = {
            'time_point': current_date,
            'total_asset': total_asset,
            'cash': cash,
            # 'holdings': holdings
        }
        
        # 添加到记录列表
        self.records.append(cur_record)

    def rebalance(self):
        """调仓逻辑，子类需要重写此方法"""
        raise NotImplementedError("子类必须实现rebalance方法")

    def buy_signal(self, data, code):
        """买入信号判断"""
        # 检查是否可以交易
        if not self.can_trade(data):
            return False
            
        # 检查是否可以买入更多股票
        if not self.can_buy_more():
            return False
            
        return True

    def sell_signal(self, data, code):
        """卖出信号判断"""
        # 检查是否有持仓
        position = self.getposition(data)
        if position.size <= 0:
            return False
            
        return True

    def can_trade(self, data):
        """检查股票是否可以交易"""

        # 检查是否停牌（成交量为0或极小）
        if self.p.check_suspension:
            if not self._check_trading_status(data):
                return False
        
        # 检查成交量是否足够
        if not self._check_volume_sufficient(data):
            return False
            
        return True

    def can_buy_more(self):
        """检查是否可以买入更多股票"""
        return self.get_current_positions_count() < self.p.max_positions

    def _check_trading_status(self, data):
        """检查股票是否停牌"""
        # 检查最近几天的成交量
        recent_volumes = []
        for i in range(min(30, len(data.volume))):
            if len(data.volume) > i:
                recent_volumes.append(data.volume[-i])
        
        # 如果最近5天都没有成交量，认为停牌
        if recent_volumes and all(vol <= 0 for vol in recent_volumes):
            return False
            
        return True

    def _check_volume_sufficient(self, data):
        """检查成交量是否足够"""
        if len(data.volume) < 20:
            return True  # 数据不足20天，不进行成交量检查
        if self.p.min_volume_ratio <= 0:  # 未设置最小成交量比例，不进行成交量检查
            return True
        # 计算20日平均成交量
        avg_volume_20 = np.mean([data.volume[-i] for i in range(1, min(21, len(data.volume) + 1))])
        current_volume = data.volume[0]
        

        # 当前成交量需要达到平均成交量的最小比例
        if avg_volume_20 > 0 and current_volume < avg_volume_20 * self.p.min_volume_ratio:
            return False
            
        return True

    def get_current_positions_count(self):
        """获取当前持仓数量"""
        count = 0
        for data in self.datas:
            position = self.getposition(data).size
            if position > 0:
                count += 1
        return count

    def _buy_stock(self, data, code):
        """买入股票"""
        if not self.buy_signal(data, code):
            return False
            
        # 根据购买模式计算买入数量
        size = self._calculate_buy_size(data, code)
        
        if size > 0:
            self.buy(data, size=size)
            self.position_records[code] = {
                'size': size,
                'buy_price': data.close[0],
                'buy_date': self.data.datetime.date(0)
            }
            # 记录买入日志
            self.log_buy(data, code, size, data.close[0])
            self.log_position_info(data, code, "买入后")
            return True
        return False

    def _sell_stock(self, data, code):
        """卖出股票"""
        if not self.sell_signal(data, code):
            return False
            
        position = self.getposition(data)
        if position.size > 0:
            size = position.size
            price = data.close[0]
            self.close(data)
            if code in self.position_records:
                del self.position_records[code]
            # 记录卖出日志
            self.log_sell(data, code, size, price)
            self.log_position_info(data, code, "卖出后")
            return True
        return False

    def _calculate_buy_size(self, data, code):
        """根据购买模式计算买入数量"""
        total_value = self.broker.getvalue()
        price = data.close[0]
        
        if price <= 0:
            return 0
            
        if self.p.purchase_mode == 'equal':
            # 等比例购买
            target_value = total_value / self.p.max_positions
            
        elif self.p.purchase_mode == 'market_cap':
            # 市值赋权购买（这里简化为等权重，实际应用中需要获取市值数据）
            target_value = total_value / self.p.max_positions
            
        elif self.p.purchase_mode == 'custom':
            # 用户自定义权重购买
            if code in self.p.weight_dict:
                total_weight = sum(self.p.weight_dict.values())
                if total_weight > 0:
                    weight = self.p.weight_dict[code] / total_weight
                    target_value = total_value * weight
                else:
                    target_value = total_value / self.p.max_positions
            else:
                # 如果股票不在权重字典中，不买入
                return 0
        else:
            # 默认等比例
            target_value = total_value / self.p.max_positions
            
        # 计算买入数量（按100股整数倍）
        size = int(target_value / price / 100) * 100
        return size
    
    def log(self, message):
        """日志记录"""
        try:
            if self.log_file:
                # 获取当前日期时间
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                log_message = f"[{current_time}] {message}\n"
                self.log_file.write(log_message)
                self.log_file.flush()  # 立即刷新到文件
        except Exception as e:
            # 如果写入失败，静默处理
            pass
    
    def log_buy(self, data, code, size, price):
        """记录买入操作"""
        self.log(f"买入 {code}: 数量={size}, 价格={price:.2f}, 金额={size * price:.2f}")
    
    def log_sell(self, data, code, size, price):
        """记录卖出操作"""
        self.log(f"卖出 {code}: 数量={size}, 价格={price:.2f}, 金额={size * price:.2f}")
    
    def log_position_info(self, data, code, action):
        """记录持仓信息"""
        position = self.getposition(data)
        self.log(f"{action} {code}: 当前持仓={position.size}, 当前价格={data.close[0]:.2f}")
        
