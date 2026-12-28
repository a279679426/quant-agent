import backtrader as bt
from collections import defaultdict
from .BaseStrategy import BaseStrategy

class ContinuousStrategy(BaseStrategy):
    """连续涨/跌策略
    根据价格连续变动趋势进行交易，可配置为追涨或抄底模式
    """
    params = (
        ('lookback_days', 7),      # 连续涨/跌天数阈值
        ('buy_days', 3),           # 连续下跌N天后买入
        ('sell_days', None),       # 连续上涨N天后卖出，None表示使用lookback_days
        ('time_window', None),     # 时间窗口，控制在2N天内，None表示不受控制
        ('use_upward', False),     # True表示追涨，False表示抄底
    )

    def __init__(self):
        super().__init__()
        self.continuous_counts = defaultdict(int)  # 记录每只股票连续涨/跌天数
        self.last_signals = {}  # 记录每只股票最后一次信号日期
        self.trade_dates = {}   # 记录每只股票的交易日期，用于时间窗口控制

        # 如果未指定sell_days，则默认使用lookback_days
        if self.p.sell_days is None:
            self.p.sell_days = self.p.lookback_days

    def buy_signal(self, data, code):
        """买入信号判断"""
        current_date = self.data.datetime.date()
        count = self.continuous_counts.get(code, 0)
        
        # 检查时间窗口限制
        if self.p.time_window is not None and code in self.trade_dates:
            days_since_last_trade = (current_date - self.trade_dates[code]).days
            if days_since_last_trade < self.p.time_window:
                return False
        
        # 检查持仓状态
        position = self.getposition(data).size
        if position != 0:
            return False
        
        # 追涨策略：连续上涨达到阈值
        if self.p.use_upward:
            return count >= self.p.lookback_days
        # 抄底策略：连续下跌达到阈值
        else:
            return count <= -self.p.buy_days

    def sell_signal(self, data, code):
        """卖出信号判断"""
        count = self.continuous_counts.get(code, 0)
        position = self.getposition(data).size
        
        if position <= 0:
            return False
        
        # 追涨策略：连续下跌达到阈值
        if self.p.use_upward:
            return count <= -self.p.sell_days
        # 抄底策略：连续上涨达到阈值
        else:
            return count >= self.p.sell_days

    def _buy_stock(self, data, code):
        """买入股票"""
        if not self.buy_signal(data, code):
            return False
        
        # 等权重分配资金
        cash_per_stock = self.broker.getcash() * 0.9 / len(self.datas)
        size = int(cash_per_stock / data.close[0])
        
        if size > 0:
            self.buy(data, size=size)
            self.trade_dates[code] = self.data.datetime.date()
            self.log_buy(data, code, size, data.close[0])
            return True
        return False

    def _sell_stock(self, data, code):
        """卖出股票"""
        if not self.sell_signal(data, code):
            return False
        
        position = self.getposition(data)
        if position.size > 0:
            self.close(data)
            self.trade_dates[code] = self.data.datetime.date()
            self.log_sell(data, code, position.size, data.close[0])
            return True
        return False

    def rebalance(self):
        """调仓逻辑：根据连续涨跌天数进行交易"""
        # 更新连续涨/跌天数
        self._update_continuous_counts()
        current_date = self.data.datetime.date()

        # 处理卖出信号
        for data in self.datas:
            code = data.name
            if self.sell_signal(data, code):
                self._sell_stock(data, code)

        # 处理买入信号
        for data in self.datas:
            code = data.name
            if self.buy_signal(data, code):
                self._buy_stock(data, code)

    def _update_continuous_counts(self):
        """更新每只股票的连续涨/跌天数"""
        for data in self.datas:
            code = data.name

            # 确保有足够的数据点
            if len(data) < 2:
                self.continuous_counts[code] = 0
                continue

            # 判断当天收盘价与前一天的比较
            if len(data.close) > 1 and data.close[0] > data.close[-1]:
                # 上涨，连续上涨天数加1，连续下跌天数重置为0
                if self.continuous_counts[code] >= 0:
                    self.continuous_counts[code] += 1
                else:
                    self.continuous_counts[code] = 1
            elif data.close[0] < data.close[-1]:
                # 下跌，连续下跌天数加1（用负数表示），连续上涨天数重置为0
                if self.continuous_counts[code] <= 0:
                    self.continuous_counts[code] -= 1
                else:
                    self.continuous_counts[code] = -1
            else:
                # 平盘，重置计数
                self.continuous_counts[code] = 0
