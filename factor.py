import inspect
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Any
from abc import ABC, abstractmethod
from scipy import stats

import warnings
warnings.filterwarnings("ignore")

# 因子基类（暂存）
class Factor(ABC):
    """因子基类，定义因子的通用接口和基础功能"""
    name: str
    description: str
    category: str
    params: Dict[str, Any]
    result_cols: List[str] = []  # 存储计算结果列名

    def __init__(self, **kwargs):
        """初始化因子实例，自动收集参数并进行验证"""
        # 初始化参数存储字典
        self.params = {}
        # 获取子类__init__方法的参数签名
        sig = inspect.signature(self.__init__)
        # 收集除self外的所有参数名
        param_names = [param.name for param in sig.parameters.values() 
                      if param.name != 'self' and param.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)]
        # 存储参数值到params字典
        for param_name in param_names:
            if param_name in kwargs:
                self.params[param_name] = kwargs[param_name]
        
        # 调用参数检查和设置方法
        self._check_and_set_params(**kwargs)

        # 默认数据列
        self.price_col = kwargs.get('price_col', 'close')
        self.time_col = kwargs.get('time_col', 'date')
        self.stock_col = kwargs.get('stock_col', 'stock_code')
        self.result_col = kwargs.get('result_col', 'factor_value')
        # 类常量定义
        self.decimal_digits = 4

    def _check_and_set_params(self, **kwargs) -> None:
        """参数检查和设置的基础实现，子类应重写此方法实现具体验证逻辑"""
        pass

    @property
    def params(self) -> Dict[str, Any]:
        """自动获取并返回因子实例的参数字典"""
        return self._params

    @params.setter
    def params(self, value: Dict[str, Any]) -> None:
        self._params = value

    def __repr__(self) -> str:
        """返回因子的字符串表示"""
        description = self.description if self.description else "无描述"
        return (f"因子名称: {self.name}\n"
                f"因子类别: {self.category}\n"
                f"因子介绍: {description}")

    @abstractmethod
    def factor_cal(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算因子值的抽象方法，子类必须实现"""
        pass
    
    # 默认指标计算函数
    def perform_metric_cal(self,
                   factor_df: pd.DataFrame,    
                   start_date: str = None,
                   end_date: str = None,
                   split_interval: str = '1M',
        ) -> Dict[str, pd.DataFrame]:
        """
        计算因子在指定时间区间内的IC值、IR值，以及每只股票的累计收益、最大回撤和收益/回撤比率等指标。
        
        参数:
            factor_df: 包含时间、股票名、因子值、收盘价的DataFrame
            start_date: 起始时间，格式如'YYYY-MM-DD'，默认使用factor_df中的最小日期
            end_date: 结束时间，格式如'YYYY-MM-DD'，默认使用factor_df中的最大日期
            split_interval: 时间切分区间，默认'1M'(月度)，支持pandas freq格式
            
        返回:
            包含以下键的字典:
            - 'IC_MEAN': IC值的均值
            - 'IR': 信息比率
            - 'cum_return': 累计收益总和
            - 'max_drawdown': 最大回撤最小值
            - 'return_drawdown_ratio': 收益回撤比
            # - 'internal_detail_df': 包含区间IC值、收益、最大回撤和收益回撤比的明细DataFrame
        """
        # 数据预处理
        factor_df = factor_df.copy()
        factor_df[self.time_col] = pd.to_datetime(factor_df[self.time_col])
        
        factor_col = self.result_col
        # 设置默认的开始和结束日期
        if start_date is None:
            start_date = factor_df[self.time_col].min().strftime('%Y-%m-%d')
        if end_date is None:
            end_date = factor_df[self.time_col].max().strftime('%Y-%m-%d')
        # 过滤时间范围
        date_mask = (factor_df[self.time_col] >= pd.to_datetime(start_date)) & \
                    (factor_df[self.time_col] <= pd.to_datetime(end_date))
        factor_df = factor_df[date_mask].sort_values([self.stock_col, self.time_col])
        
        # 检查必要列
        required_cols = [self.time_col, self.stock_col, factor_col, self.price_col]
        missing_cols = [col for col in required_cols if col not in factor_df.columns]
        if missing_cols:
            existing_cols = factor_df.columns.tolist()
            raise ValueError(
                f"因子数据缺少必要列: {missing_cols}\n"
                f"实际存在的列: {existing_cols}"
            )
        
        # 计算未来一期收益率 (t期因子对应t+1期收益)
        factor_df['future_return'] = factor_df.groupby(self.stock_col)[self.price_col].pct_change().shift(-1)
        
        # ----------------------
        # 计算IC值 (信息系数)
        # ----------------------
        ic_results = []
        for interval, group in factor_df.groupby(pd.Grouper(key=self.time_col, freq=split_interval)):
            valid_data = group[[factor_col, 'future_return']].dropna()
            if len(valid_data) < 2:
                ic = np.nan
            else:
                # 计算Spearman秩相关系数
                ic, _ = stats.spearmanr(valid_data[factor_col], valid_data['future_return'])
            ic_results.append({
                'interval': interval.strftime('%Y-%m-%d'),  # 标准化时间格式
                'IC': ic
            })
        ic_df = pd.DataFrame(ic_results)
        valid_ic = ic_df['IC'].fillna(0.0)
        
        # # ----------------------
        # # 计算股票区间指标
        # # ----------------------
        # stock_groups = factor_df.groupby([
        #     self.stock_col, 
        #     pd.Grouper(key=self.time_col, freq=split_interval)
        # ])
        
        # # 累计收益
        # def calculate_cum_return(group):
        #     if len(group) < 2:
        #         return np.nan
        #     first_close = group[self.price_col].iloc[0]
        #     last_close = group[self.price_col].iloc[-1]
        #     return (last_close / first_close) - 1
        
        # stock_returns = stock_groups.apply(calculate_cum_return).reset_index(name='cumulative_return')
        
        # # 最大回撤
        # def calculate_max_drawdown(group):
        #     if len(group) < 2:
        #         return np.nan
        #     group_sorted = group.sort_values(self.time_col)
        #     nav = group_sorted[self.price_col] / group_sorted[self.price_col].iloc[0]
        #     peak = nav.cummax()
        #     drawdown = (nav - peak) / peak
        #     return drawdown.min()  # 返回最大回撤(负值)
        
        # stock_drawdowns = stock_groups.apply(calculate_max_drawdown).reset_index(name='max_drawdown')
        
        # # 合并股票指标
        # stock_metrics = stock_returns.merge(stock_drawdowns, on=[self.stock_col, self.time_col])
        # stock_metrics['return_drawdown_ratio'] = stock_metrics.apply(
        #     lambda x: x['cumulative_return'] / abs(x['max_drawdown']) 
        #     if x['max_drawdown'] != 0 and not pd.isna(x['max_drawdown']) else np.nan, axis=1
        # )
        
        # # 标准化区间格式，用于合并
        # stock_metrics['interval'] = stock_metrics[self.time_col].dt.strftime('%Y-%m-%d')
        
        # # ----------------------
        # # 构建明细结果internal_detail_df
        # # ----------------------
        # metric_detail = stock_metrics[[self.stock_col, 'interval', 'cumulative_return', 'max_drawdown', 'return_drawdown_ratio']]
        # internal_detail_df = metric_detail.merge(ic_df,on='interval',how='outer')
        
        # # ----------------------
        # # 计算单值指标
        # # ----------------------
        # valid_returns = stock_metrics['cumulative_return'].dropna()
        # valid_dd = stock_metrics['max_drawdown'].dropna()
        
        metrics = {
            # IC均值
            'IC_MEAN': round(valid_ic.mean(), self.decimal_digits) if not valid_ic.empty else np.nan,
            # 信息比率
            'IR': round(valid_ic.mean() / valid_ic.std(), self.decimal_digits) 
                if len(valid_ic) > 1 and valid_ic.std() > 0 else 0.0,
            # # 累计收益总和
            # 'cum_return': round(valid_returns.sum(), self.decimal_digits) if not valid_returns.empty else np.nan,
            # # 最大回撤最小值
            # 'max_drawdown': round(valid_dd.min(), self.decimal_digits) if not valid_dd.empty else np.nan,
            # # 收益回撤比
            # 'return_drawdown_ratio': round(valid_returns.sum() / abs(valid_dd.min()), self.decimal_digits)
            #                         if not valid_returns.empty and not valid_dd.empty and valid_dd.min() != 0 
            #                         else np.nan,
            # # 明细数据
            # 'internal_detail_df': internal_detail_df
        }
        
        return metrics


# 移动平均线
class MA(Factor):
    """
    移动平均线(MA)因子类，继承自Factor基类

    ### 使用示例
    # 1. 计算简单移动平均线(SMA)
    # 创建5日简单移动平均线实例
    sma_factor = MA(
        price_col='close',  # 使用收盘价计算
        window=5,           # 时间窗口为5天
        ma_type='sma',      # SMA类型
        include_metadata=True  # 包含股票代码和日期
    )
    # 2. 计算指数移动平均线(EMA)
    # 创建10日指数移动平均线实例
    ema_factor = MA(
        price_col='open',   # 使用开盘价计算
        window=10,          # 时间窗口为10天
        ma_type='ema',      # EMA类型
        adjust=False,       # 不使用调整模式
        include_metadata=True  # 包含元数据
    )
    """
    name: str = "MA(移动平均线)"
    description: str = (
        "MA是金融技术分析的基础趋势指标，通过计算一段时间内的平均价格平滑短期波动，"
        "帮助判断价格趋势方向。包含两种核心类型:\n"
        "- SMA(简单移动平均)：算术平均，反映历史平均成本，滞后性较强;\n"
        "- EMA(指数移动平均)：对近期价格赋予更高权重，更灵敏捕捉趋势变化。"
    )
    category: str = "趋势因子"

    def __init__(self,
                 window: int = 5,
                 ma_type: str = 'sma',
                 adjust: bool = False,
                 include_metadata: bool = True):
        """初始化MA因子实例"""
        super().__init__(window=window, ma_type=ma_type, 
                         adjust=adjust, include_metadata=include_metadata)

    def _check_and_set_params(self, window: int, ma_type: str, 
                             adjust: bool, include_metadata: bool) -> None:
        """验证并设置MA因子的参数"""
        # 验证窗口参数
        if not isinstance(window, int) or window <= 0:
            raise ValueError(f"时间窗口必须是正整数，当前值: {window}")
        # 验证MA类型参数
        ma_type_lower = ma_type.lower()
        if ma_type_lower not in ['sma', 'ema']:
            raise ValueError(f"不支持的MA类型: {ma_type}，可选类型为'sma'和'ema'")
        # 验证其他参数
        if not isinstance(adjust, bool):
            raise ValueError(f"adjust必须是布尔值，当前值: {adjust}")
        if not isinstance(include_metadata, bool):
            raise ValueError(f"include_metadata必须是布尔值，当前值: {include_metadata}")

        # 设置参数为实例属性
        self.window = window
        self.ma_type = ma_type_lower
        self.adjust = adjust
        self.include_metadata = include_metadata

    def factor_cal(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算移动平均线指标"""
        # 检查必要的字段
        required_cols: List[str] = [self.price_col]
        if self.include_metadata:
            required_cols.extend(['stock_code', 'date'])
            
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"数据中缺少计算所需的列: {col}")

        # 根据MA类型计算不同的移动平均线
        ma_value: pd.Series
        result_col: str
        
        if self.ma_type == 'sma':
            ma_value = df[self.price_col].rolling(
                window=self.window, min_periods=1
            ).mean().round(self.decimal_digits)
            result_col = f"SMA_{self.window}"
        else:  # ema类型
            ma_value = df[self.price_col].ewm(
                span=self.window, min_periods=1, adjust=self.adjust
            ).mean().round(self.decimal_digits)
            result_col = f"EMA_{self.window}"

        # 构建结果DataFrame
        result: pd.DataFrame
        if self.include_metadata:
            result = df[['stock_code', 'date',self.price_col]].copy()
            result[result_col] = ma_value
        else:
            result = pd.DataFrame({result_col: ma_value})
        
        # 更新结果列名列表
        self.result_col = result_col
        return result

# 指数平滑异同平均线    
class MACD(Factor):
    """
    MACD(指数平滑异同平均线)因子类，继承自Factor基类
    
    ### 使用示例
    # 创建标准参数的MACD实例
    macd_factor = MACD(
        price_col='close',      # 使用收盘价计算
        fast_period=12,         # 快速周期为12
        slow_period=26,         # 慢速周期为26
        signal_period=9,        # 信号周期为9
        multiply=2.0,           # 柱状线乘数为2.0
        include_metadata=True   # 包含股票代码和日期
    )
    # 假设df为包含'close'列的DataFrame
    # result = macd_factor.cal(df)
    # 结果将包含'MACD_fast12_slow26_sign9'列
    """
    name: str = "MACD(指数平滑异同平均线)"
    description: str = (
        "MACD是股票技术分析中常用的趋势指标,通过计算短期和长期指数移动平均线的差值,"
        "反映市场的趋势强度和潜在转折点。包含三个核心组成部分:\n"
        "- DIF(差离值)：快速EMA减去慢速EMA\n"
        "- DEA(信号线)：DIF的指数移动平均\n"
        "- MACD柱状线：DIF与DEA的差值(通常乘以2)"
    )
    category: str = "动量因子"

    def __init__(self,
                 fast_period: int = 12,
                 slow_period: int = 26,
                 signal_period: int = 9,
                 multiply: float = 2.0,
                 include_metadata: bool = True):
        """初始化MACD因子实例"""
        super().__init__(fast_period=fast_period, slow_period=slow_period,
                         signal_period=signal_period, multiply=multiply, include_metadata=include_metadata)

    def _check_and_set_params(self, fast_period: int, slow_period: int,
                             signal_period: int, multiply: float, include_metadata: bool) -> None:
        """验证并设置MACD因子的参数"""
        if not isinstance(fast_period, int) or fast_period <= 0:
            raise ValueError(f"快速周期必须是正整数，当前值: {fast_period}")
        if not isinstance(slow_period, int) or slow_period <= 0:
            raise ValueError(f"慢速周期必须是正整数，当前值: {slow_period}")
        if not isinstance(signal_period, int) or signal_period <= 0:
            raise ValueError(f"信号周期必须是正整数，当前值: {signal_period}")
        if fast_period >= slow_period:
            raise ValueError(f"快速周期必须小于慢速周期，当前值: {fast_period}, {slow_period}")
        if not isinstance(multiply, (int, float)):
            raise ValueError(f"乘数必须是数字，当前值: {multiply}")
        if not isinstance(include_metadata, bool):
            raise ValueError(f"include_metadata必须是布尔值，当前值: {include_metadata}")

        # 设置参数为实例属性
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period
        self.multiply = multiply
        self.include_metadata = include_metadata

    def factor_cal(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算MACD指标"""
        # 检查必要的字段
        required_cols: List[str] = [self.price_col]
        if self.include_metadata:
            required_cols.extend(['stock_code', 'date'])
            
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"数据中缺少计算所需的列: {col}")

        # 计算EMA
        fast_ema = df[self.price_col].ewm(
            span=self.fast_period, min_periods=1, adjust=False
        ).mean()
        slow_ema = df[self.price_col].ewm(
            span=self.slow_period, min_periods=1, adjust=False
        ).mean()

        # 计算DIF（差离值）
        dif = (fast_ema - slow_ema).round(self.decimal_digits)
        
        # 计算DEA（信号线）
        dea = dif.ewm(
            span=self.signal_period, min_periods=1, adjust=False
        ).mean().round(self.decimal_digits)
        
        # 计算MACD柱状线
        macd_line = ((dif - dea) * self.multiply).round(self.decimal_digits)

        # 构建结果DataFrame
        result: pd.DataFrame
        if self.include_metadata:
            result = df[['stock_code', 'date',self.price_col]].copy()
        else:
            result = pd.DataFrame(index=df.index)

        # 添加计算结果列
        # result[f'DIF_fast{self.fast_period}_slow{self.slow_period}'] = dif
        # result[f'DEA_sign{self.signal_period}'] = dea
        result_col = f'MACD_fast{self.fast_period}_slow{self.slow_period}_sign{self.signal_period}'
        result[result_col] = macd_line
        
        # 更新结果列名列表
        self.result_col = result_col
        
        return result

# 连续上涨/下跌类
class ContinuousMomentum(Factor):
    """
    连续动量因子，用于计算股票价格连续上涨或下跌N天的情况。

    通过检测价格变动是否超过设定阈值，识别持续的上涨或下跌趋势。
    核心功能：
    - 支持检测连续上涨('up')或下跌('down')两种模式
    - 可设置价格变动阈值过滤微小波动
    - 提供最大窗口限制避免过长趋势被误判
    - 支持反向评分和元数据包含控制

    ### 创建连续上涨3天的动量因子实例
    up_momentum = ContinuousMomentum(
        price_col='close',        # 使用收盘价计算
        continuous_window=3,      # 连续上涨阈值为3天
        price_threshold=0.01,     # 价格变动阈值为1%
        mode='up',                # 检测上涨模式
        max_window=10,            # 最大窗口为10天
        consider_max_window=True, # 考虑最大窗口限制
        ignore_flat=True,         # 忽略持平情况
        reverse_score=False,      # 不反转评分
        include_metadata=True     # 包含元数据列
    )
    - 假设df为包含'close'列的DataFrame
    - result = up_momentum.cal(df)
    - 结果将包含'up3d_tag'列，标记连续上涨状态
    """
    name: str = "连续动量因子"
    description: str = (
        "连续动量因子，用于计算股票价格连续上涨或下跌N天的情况。\n"
        "- cal: 计算连续天数和基础指标\n"
    )
    category: str = "动量因子"

    def __init__(self,
                 continuous_window: int = 1,
                 price_threshold: float = 0.0,
                 mode: str = 'up',
                 max_window: int|str = 'default',
                 consider_max_window: bool = True,
                 ignore_flat: bool = True,
                 reverse_score: bool = False,
                 include_metadata: bool = True):
        """初始化连续动量因子实例"""
        # 处理max_window的默认值（为continuous_window的10倍）
        if max_window == 'default':
            max_window = continuous_window * 10
            
        super().__init__(continuous_window=continuous_window,
                         price_threshold=price_threshold,
                         mode=mode,
                         ignore_flat=ignore_flat,
                         max_window=max_window,
                         consider_max_window=consider_max_window,
                         reverse_score=reverse_score,
                         include_metadata=include_metadata)

    def _check_and_set_params(self, continuous_window: int, max_window: int,
                             price_threshold: float, mode: str, ignore_flat: bool,
                             consider_max_window: bool, reverse_score: bool,
                             include_metadata: bool) -> None:
        """验证并设置参数"""
        # 验证动量阈值
        if not isinstance(continuous_window, int) or continuous_window <= 0:
            raise ValueError(f"动量阈值必须是正整数，当前值: {continuous_window}")
        
        # 验证最大窗口
        if max_window is not None:
            if not isinstance(max_window, int) or max_window <= 0:
                raise ValueError(f"最大窗口必须是正整数或None，当前值: {max_window}")
            if max_window < continuous_window:
                raise ValueError(f"最大窗口不能小于动量阈值，当前窗口: {max_window}, 阈值: {continuous_window}")
        
        # 验证价格变动阈值
        if not isinstance(price_threshold, (int, float)):
            raise ValueError(f"价格变动阈值必须是数字，当前值: {price_threshold}")
        if price_threshold < 0:
            raise ValueError(f"价格变动阈值不能为负数，当前值: {price_threshold}")
        
        # 验证模式参数
        valid_modes = ['up', 'down']
        mode_lower = mode.lower()
        if mode_lower not in valid_modes:
            raise ValueError(f"不支持的模式: {mode}，可选模式为{valid_modes}")

        # 设置参数为实例属性
        self.continuous_window = continuous_window
        self.price_threshold = price_threshold
        self.mode = mode_lower
        self.ignore_flat = ignore_flat
        self.max_window = max_window
        self.consider_max_window = consider_max_window
        self.reverse_score = reverse_score
        self.include_metadata = include_metadata

    def factor_cal(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算因子值（连续天数和基础指标）"""
        # 检查必要的字段
        required_cols: List[str] = [self.price_col]
        if self.include_metadata:
            required_cols.extend(['stock_code', 'date'])
            
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"数据中缺少计算所需的列: {col}")
        
        # 确保数据按日期排序并创建副本避免修改原数据
        if not df.index.is_monotonic_increasing:
            df = df.sort_index().copy()
        else:
            df = df.copy()
        
        # 计算价格变动百分比
        price_change = df[self.price_col].pct_change().round(self.decimal_digits)
        price_change.fillna(0, inplace=True)
        
        # 根据价格变动阈值确定原始方向
        raw_direction = np.where(price_change > self.price_threshold, 1,
                         np.where(price_change < -self.price_threshold, -1, 0))
        
        # 处理持平情况
        if self.ignore_flat:
            direction_series = pd.Series(raw_direction, index=df.index)
            direction_series = direction_series.mask(direction_series == 0).ffill().fillna(0)
            if direction_series.iloc[0] == 0:
                direction_series.iloc[0] = 0
        else:
            direction_series = pd.Series(raw_direction, index=df.index)
        
        # 计算连续相同方向的分组
        group = (direction_series != direction_series.shift()).cumsum().values
        if not self.ignore_flat:
            group[raw_direction == 0] = -1
        
        # 计算组内递增序号
        df['direction'] = direction_series.values
        df['group'] = group
        df['group_rank'] = np.where(
            df['group'] != -1,
            df.groupby('group').cumcount() + 1,
            0
        )
        
        # 根据模式计算相应的连续天数
        if self.mode == 'up':
            consecutive_days = np.where(df['direction'] == 1, df['group_rank'], 0)
            result_col = f"up{self.continuous_window}d_tag"
        else:
            consecutive_days = np.where(df['direction'] == -1, df['group_rank'], 0)
            result_col = f"down{self.continuous_window}d_tag"
        
        # 生成动量标记
        if self.max_window is not None:
            momentum_tag = np.select(
                [
                    consecutive_days < self.continuous_window,
                    (consecutive_days >= self.continuous_window) & (consecutive_days <= self.max_window),
                    consecutive_days > self.max_window
                ],
                [0, 1, 2]
            )
        else:
            momentum_tag = np.where(consecutive_days >= self.continuous_window, 1, 0)
        
        # 构建结果DataFrame
        result: pd.DataFrame
        if self.include_metadata:
            result = df[['stock_code', 'date',self.price_col]].copy()
        else:
            result = pd.DataFrame(index=df.index)
        
        # 添加计算结果列
        # days_col = f"{self.mode}_days"
        # result[days_col] = consecutive_days
        result[result_col] = momentum_tag
        
        # 设置计算状态和保存中间结果
        self._has_calculated_factor = True
        self.result_col = result_col
        return result

# 基本数据阈值类
class CondFactor(Factor):
    """
    基础标签因子类，继承自Factor基类
    
    ### 使用示例
    # 定义条件列表：(列名, 条件, 阈值)
    conditions = [
        ('close', 'over', 100),      # 收盘价 > 100
        --('volume', 'below', 500000), # 成交量 < 500000
        --('pe', 'equal', 15)          # 市盈率 == 15
    ]
    # 创建CondFactor实例
    factor = CondFactor(
        conditions=conditions,       # 条件列表
        include_metadata=True        # 包含元数据列(stock_code, date)
    )
    """
    name: str = "CondFactor(基础因子)"
    description: str = (
    """
    CondFactor是用于根据阈值条件生成标签的基础因子，通过比较数据列与设定阈值的关系，
    生成二值化标签(1表示满足条件，0表示不满足)。支持单个或多个条件，以及多条件组合判断。
    条件比较类型包括:
    - over: 大于阈值
    - below: 小于阈值
    - equal: 等于阈值
    多条件组合时可选择'all'(所有条件满足)或'any'(任一条件满足)模式，生成mix_factor_tag综合标签。
    """
    )
    category: str = "基础因子"

    def __init__(self, conditions: List[Tuple[str, str, float]], 
                 include_metadata: bool = True):
        """初始化CondFactor因子实例
        
        参数:
            conditions: 阈值条件列表，每个元素为(列名, 条件, 阈值)的元组
                        条件支持'over'(大于)、'below'(小于)、'equal'(等于)
            mix_condition: 多条件组合方式，'all'表示所有条件满足，'any'表示任一条件满足
            mix_tag_name: 多条件组合标签名称
            include_metadata: 是否包含元数据列(stock_code, date)
        """
        super().__init__(conditions=conditions,
                         include_metadata=include_metadata)
    
    def _check_and_set_params(self, 
                              conditions: List[Tuple[str, str, float]],
                              include_metadata: bool) -> None:
        """验证并设置CondFactor因子的参数"""
        # 验证conditions参数
        valid_operators = ['over', 'below', 'equal']
        if not isinstance(conditions, list) or not conditions:
            raise ValueError(f"conditions必须是非空列表，当前值: {conditions}")
        
        columns = set()
        for threshold in conditions:
            if not isinstance(threshold, tuple) or len(threshold) != 3:
                raise ValueError(f"阈值条件必须是包含(列名, 条件, 阈值)的元组，当前值: {threshold}")
            
            col, op, value = threshold
            if col in columns:
                raise ValueError(f"列名'{col}'在conditions中重复出现")
            columns.add(col)
            
            if op.lower() not in valid_operators:
                raise ValueError(f"不支持的操作符: {op}，可选操作符为{valid_operators}")
            if not isinstance(value, (int, float)):
                raise ValueError(f"阈值必须是数字，当前值: {value}")

        # 设置参数为实例属性
        self.conditions = conditions
        self.include_metadata = include_metadata
        

    def factor_cal(self, df: pd.DataFrame) -> pd.DataFrame:
        """根据阈值条件计算标签因子"""

        # 创建结果DataFrame
        result: pd.DataFrame
        if self.include_metadata:
            result = df[['stock_code', 'date',self.price_col]].copy()
        else:
            result = pd.DataFrame(index=df.index)

        # 计算每个阈值条件的标签
        for col, op, value in self.conditions:
            op = op.lower()
            # 生成标签列名
            result_col = f"{col}_{op}_{value}_tag"
            
            # 根据操作符计算标签(1满足条件，0不满足)
            if op == 'over':
                tag_value = (df[col] > value).astype(int)
            elif op == 'below':
                tag_value = (df[col] < value).astype(int)
            else:  # equal
                tag_value = (df[col] == value).astype(int)
            # 将标签添加到结果DataFrame
            result[result_col] = tag_value

        # 更新结果列名列表
        self.result_col = result_col
        return result
    



# 映射因子类名到实际类（需包含所有可能用到的因子类）
FACTOR_MAP = {
    'MA': MA,
    'MACD': MACD,
    'ContinuousMomentum': ContinuousMomentum,
    'CondFactor': CondFactor
    # 新增因子类时需在此添加映射
}
