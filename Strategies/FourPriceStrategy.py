import backtrader as bt
from .BaseStrategy import BaseStrategy

class FourPriceStrategy(BaseStrategy):
    '''菲阿里四价策略
    基于昨日开盘价、最高价、最低价和收盘价计算支撑阻力位，
    当价格突破前高（加上突破阈值）时买入，突破前低（减去突破阈值）时卖出。
    '''
    params = (
        ('breakout_threshold', 0.01),  # 突破阈值百分比
        ('hold_days', 5),               # 持仓天数
        ('rule', 'breakout'),           # 交易规则: 'breakout'(突破), 'reverse'(反转)
    )

    def __init__(self):
        super().__init__()
        self.trade_dates = {}
        # 存储每只股票的四价数据
        self.four_prices = {}

    def rebalance(self):
        current_date = self.datetime[0]
        # 更新四价数据（使用昨日数据）
        self._update_four_prices()

        # 执行交易逻辑
        self._execute_trades(current_date)

    def _update_four_prices(self):
        """更新每只股票的四价数据（昨日高点、低点、收盘价和今日开盘价）"""
        for data in self.datas:
            code = data.name
            # 确保有足够的数据
            if len(data) > 1:
                self.four_prices[code] = {
                    'high': data.high[-1],
                    'low': data.low[-1],
                    'close': data.close[-1],
                    'open': data.open[0]
                }

    def _execute_trades(self, current_date):
        """执行交易：根据规则参数决定买入/卖出时机"""
        for data in self.datas:
            code = data.name
            if code not in self.four_prices:
                continue

            prices = self.four_prices[code]
            current_price = data.close[0]
            position = self.getposition(data).size

            # 检查持仓天数，达到持有天数则平仓
            if code in self.trade_dates:
                # 确保current_date和trade_date是datetime对象
                days_held = (current_date - self.trade_dates[code]).days if not self.trade_dates[code] else 0
                if days_held >= self.p.hold_days and position > 0:
                    self._sell_stock(data, code)
                    del self.trade_dates[code]

            # 无持仓时检查突破
            if position == 0:
                if self.p.rule == 'breakout':
                    # 突破策略：向上突破昨日高点买入，向下突破昨日低点卖出
                    breakout_high = prices['high'] * (1 + self.p.breakout_threshold)
                    if current_price > breakout_high:
                        self._buy_stock(data, code)
                        self.trade_dates[code] = current_date

                    breakout_low = prices['low'] * (1 - self.p.breakout_threshold)
                    if current_price < breakout_low:
                        self._sell_stock(data, code)
                        if code in self.trade_dates:
                            del self.trade_dates[code]
                        
                elif self.p.rule == 'reverse':
                    # 反转策略：向下突破昨日低点买入，向上突破昨日高点卖出
                    breakout_low = prices['low'] * (1 - self.p.breakout_threshold)
                    if current_price < breakout_low:
                        self._buy_stock(data, code)
                        self.trade_dates[code] = current_date

                    breakout_high = prices['high'] * (1 + self.p.breakout_threshold)
                    if current_price > breakout_high:
                        self._sell_stock(data, code)
                        if code in self.trade_dates:
                            del self.trade_dates[code]

    def _buy_stock(self, data, code):
        """买入股票"""
        if self.buy_signal(data, code):
            return super()._buy_stock(data, code)
        return False

    def _sell_stock(self, data, code):
        """卖出股票"""
        if self.sell_signal(data, code):
            return super()._sell_stock(data, code)
        return False
