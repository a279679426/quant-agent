import backtrader as bt
from .BaseStrategy import BaseStrategy

class MovingAverageStrategy(BaseStrategy):
    """移动均线策略
    短期均线上穿长期均线时买入，下穿时卖出
    """
    params = (
        ('short_period', 5),     # 短期移动平均线周期
        ('long_period', 20),     # 长期移动平均线周期
        ('rule', 'golden_cross'), # 交易规则: 'golden_cross'(金叉买入), 'death_cross'(死叉买入)
    )

    def __init__(self):
        super().__init__()
        # 为每只股票计算移动平均线
        self.ma_crossovers = {}
        for data in self.datas:
            code = data._name
            # 计算短期和长期移动平均线
            short_ma = bt.indicators.SimpleMovingAverage(data.close, period=self.p.short_period)
            long_ma = bt.indicators.SimpleMovingAverage(data.close, period=self.p.long_period)
            # 计算均线交叉
            crossover = bt.indicators.CrossOver(short_ma, long_ma)
            self.ma_crossovers[code] = (short_ma, long_ma, crossover)

    def rebalance(self):
        """调仓逻辑：根据规则参数决定买入/卖出时机"""
        for data in self.datas:
            code = data._name
            if code not in self.ma_crossovers:
                continue

            short_ma, long_ma, crossover = self.ma_crossovers[code]
            position = self.getposition(data).size

            if self.p.rule == 'golden_cross':
                # 金叉策略：短期均线上穿长期均线时买入，下穿时卖出
                if crossover > 0 and position == 0:
                    self._buy_stock(data, code)
                elif crossover < 0 and position > 0:
                    self._sell_stock(data, code)
                    
            elif self.p.rule == 'death_cross':
                # 死叉策略：短期均线下穿长期均线时买入，上穿时卖出（反向策略）
                if crossover < 0 and position == 0:
                    self._buy_stock(data, code)
                elif crossover > 0 and position > 0:
                    self._sell_stock(data, code)
