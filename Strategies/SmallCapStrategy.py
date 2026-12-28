import backtrader as bt
from .BaseStrategy import BaseStrategy

class SmallCapStrategy(BaseStrategy):
    """小市值策略，选择市值最小的n只股票"""
    def __init__(self):
        super().__init__()
        self.market_caps = {}  # 存储市值数据

    def rebalance(self):
        """调仓逻辑：选择市值最小的n只股票"""
        # 更新市值数据
        self._update_market_caps()
        
        # 筛选出有有效市值数据的股票
        valid_stocks = [(code, cap) for code, cap in self.market_caps.items() if cap > 0]

        # 按市值从小到大排序，选择市值最小的n只股票
        valid_stocks.sort(key=lambda x: x[1])
        selected_stocks = [code for code, _ in valid_stocks[:self.p.max_positions]]

        # 平掉不在选中列表中的股票
        for data in self.datas:
            code = data.name
            if code not in selected_stocks and self.getposition(data).size > 0:
                self._sell_stock(data, code)

            # 买入选中的股票
            if code in selected_stocks and self.buy_signal(data, code):
                self._buy_stock(data, code)

    def _update_market_caps(self):
        """更新每只股票的市值数据"""
        for data in self.datas:
            code = data.name
            self.market_caps[code] = data.total_market_value[-1]
