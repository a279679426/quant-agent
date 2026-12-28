import backtrader as bt
from .BaseStrategy import BaseStrategy

class BollingerBandStrategy(BaseStrategy):
    """布林线均值回归策略
    当价格触及下轨时买入，触及上轨时卖出
    """
    params = (
        ('window', 20),         # 布林线计算窗口
        ('num_std', 2),         # 标准差倍数
        ('rule', 'mean_reversion'), # 交易规则: 'mean_reversion'(均值回归), 'momentum'(趋势跟踪)
    )

    def __init__(self):
        super().__init__()
        # 为每只股票计算布林线指标
        self.bollinger_bands = {}
        for data in self.datas:
            code = data.name
            # 计算移动平均线
            sma = bt.indicators.SimpleMovingAverage(data.close, period=self.p.window)
            # 计算标准差
            std = bt.indicators.StandardDeviation(data.close, period=self.p.window)
            # 计算上轨和下轨
            upper = sma + self.p.num_std * std
            lower = sma - self.p.num_std * std
            self.bollinger_bands[code] = (sma, upper, lower)

    def buy_signal(self, data, code):
        """买入信号判断"""
        if code not in self.bollinger_bands:
            return False
        
        sma, upper, lower = self.bollinger_bands[code]
        current_price = data.close[0]
        position = self.getposition(data).size
        
        if position != 0:
            return False
        
        if self.p.rule == 'mean_reversion':
            return current_price < lower[0]
        elif self.p.rule == 'momentum':
            return current_price > upper[0]
        return False

    def sell_signal(self, data, code):
        """卖出信号判断"""
        if code not in self.bollinger_bands:
            return False
        
        sma, upper, lower = self.bollinger_bands[code]
        current_price = data.close[0]
        position = self.getposition(data).size
        
        if position <= 0:
            return False
        
        if self.p.rule == 'mean_reversion':
            return current_price > upper[0]
        elif self.p.rule == 'momentum':
            return current_price < lower[0]
        return False

    def _buy_stock(self, data, code):
        """买入股票"""
        if not self.buy_signal(data, code):
            return False
        
        # 等权重分配资金
        cash_per_stock = self.broker.getcash() * 0.9 / len(self.datas)
        size = int(cash_per_stock / data.close[0])
        
        if size > 0:
            self.buy(data, size=size)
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
            self.log_sell(data, code, position.size, data.close[0])
            return True
        return False

    def rebalance(self):
        """调仓逻辑：根据规则参数决定买入/卖出时机"""
        for data in self.datas:
            code = data.name
            position = self.getposition(data).size

            if position == 0 and self.buy_signal(data, code):
                self._buy_stock(data, code)
            elif position > 0 and self.sell_signal(data, code):
                self._sell_stock(data, code)
