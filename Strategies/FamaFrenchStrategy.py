from .BaseStrategy import BaseStrategy
import backtrader as bt
import numpy as np

class FamaFrenchStrategy(BaseStrategy):
    """Fama-French三因子策略
    基于市值(SMB)、价值(HML)和市场风险溢价(MKT)因子进行选股
    通常选择小市值高价值股票组合
    """
    params = (
        ('size_deciles', 3),          # 市值分组数量
        ('value_deciles', 3),         # 价值分组数量
        ('factor_source', 'data'),    # 因子数据来源: 'data'(从数据中获取), 'custom'(自定义因子)
    )

    def __init__(self):
        super().__init__()
        self.size_data = {}
        self.value_data = {}
        # 存储已选择的股票
        self.selected_stocks = []

    def buy_signal(self, data, code):
        """买入信号判断：基于是否在选中的股票列表中"""
        # 检查是否已经持仓
        position = self.getposition(data).size
        if position != 0:
            return False
        
        # 检查是否在选中的股票列表中
        return code in self.selected_stocks

    def sell_signal(self, data, code):
        """卖出信号判断：基于是否不在选中的股票列表中"""
        # 检查是否没有持仓
        position = self.getposition(data).size
        if position <= 0:
            return False
        
        # 检查是否不在选中的股票列表中
        return code not in self.selected_stocks

    def _buy_stock(self, data, code):
        """买入股票"""
        if not self.buy_signal(data, code):
            return False
        
        # 检查是否停牌
        if self.p.check_suspension:
            if not self._check_trading_status(data):
                return False
        
        # 检查成交量
        if self.p.min_volume_ratio is not None:
            if not self._check_volume(data):
                return False
        
        # 根据购买模式分配资金
        cash_per_stock = self._calculate_position_size(len(self.selected_stocks))
        size = int(cash_per_stock / data.close[0])
        
        if size > 0:
            self.buy(data, size=size)
            self.log(f"买入 {code}: {size} 股, 价格: {data.close[0]}")
            return True
        return False

    def _sell_stock(self, data, code):
        """卖出股票"""
        if not self.sell_signal(data, code):
            return False
        
        position = self.getposition(data)
        if position.size > 0:
            self.close(data)
            self.log(f"卖出 {code}: {position.size} 股, 价格: {data.close[0]}")
            return True
        return False

    def _check_trading_status(self, data):
        """检查股票交易状态，避免停牌"""
        # 检查最近5天是否有交易（收盘价是否有变化）
        if len(data) > 5:
            # 简单判断：如果最近5天收盘价相同，可能停牌
            recent_closes = [data.close[i] for i in range(-5, 0)]
            if len(set(recent_closes)) <= 1:
                return False
        return True

    def _check_volume(self, data):
        """检查股票成交量是否满足要求"""
        if hasattr(data, 'volume') and data.volume[0] > 0:
            # 这里简化处理，实际可能需要更复杂的成交量分析
            return True
        return False

    def _calculate_position_size(self, num_selected):
        """计算每只股票的资金分配"""
        if num_selected <= 0:
            return 0
        
        available_cash = self.broker.getcash() * 0.9  # 预留10%现金
        
        # 根据购买模式计算每只股票的资金分配
        if self.p.purchase_mode == 'equal':
            return available_cash / num_selected
        else:
            # 默认等比例分配
            return available_cash / num_selected

    def rebalance(self):
        """调仓逻辑：基于Fama-French三因子模型选择股票"""
        # 获取所有股票的市值和价值因子数据
        stock_factors = []
        for data in self.datas:
            code = data._name
            # 尝试从不同来源获取因子数据
            if self.p.factor_source == 'data':
                # 假设市值和账面价值数据已添加到data对象中
                if hasattr(data, 'market_cap') and hasattr(data, 'book_value'):
                    # 计算账面市值比（价值因子）
                    if data.market_cap != 0:
                        bm_ratio = data.book_value / data.market_cap
                        stock_factors.append((data, code, data.market_cap, bm_ratio))
            else:
                # 这里可以添加自定义因子计算逻辑
                # 为了演示，我们使用默认值
                market_cap = 1000000  # 示例值
                book_value = 500000   # 示例值
                bm_ratio = book_value / market_cap
                stock_factors.append((data, code, market_cap, bm_ratio))

        if not stock_factors:
            self.log("没有足够的因子数据进行调仓")
            return

        # 按市值排序并分组
        stock_factors.sort(key=lambda x: x[2])
        size_groups = np.array_split(stock_factors, self.p.size_deciles)
        
        # 小市值组（SMB因子）
        small_cap_stocks = size_groups[0] if len(size_groups) > 0 else []
        # 大市值组
        large_cap_stocks = size_groups[-1] if len(size_groups) > 0 else []

        # 在小市值组内按价值因子（账面市值比）排序
        small_cap_stocks.sort(key=lambda x: x[3], reverse=True)
        # 在大市值组内按价值因子排序
        large_cap_stocks.sort(key=lambda x: x[3], reverse=True)
        
        # 选择小市值高价值股票（预期表现最好的组合）
        self.selected_stocks = []
        # 从小市值组选择前n/2只股票
        n_small = min(self.p.max_positions // 2, len(small_cap_stocks))
        self.selected_stocks.extend([code for _, code, _, _ in small_cap_stocks[:n_small]])
        
        # 从大市值组选择剩余需要的股票（作为对比或补充）
        remaining = max(0, self.p.max_positions - n_small)
        n_large = min(remaining, len(large_cap_stocks))
        self.selected_stocks.extend([code for _, code, _, _ in large_cap_stocks[:n_large]])

        # 执行调仓
        self._rebalance_portfolio()

    def _rebalance_portfolio(self):
        """根据选择的股票调整投资组合"""
        for data in self.datas:
            code = data._name
            position = self.getposition(data).size

            if position == 0 and code in self.selected_stocks:
                self._buy_stock(data, code)
            elif position > 0 and code not in self.selected_stocks:
                self._sell_stock(data, code)
