from ftplib import all_errors
import pandas as pd
import numpy as np
import backtrader as bt
import traceback
import json
import xxhash

from datetime import datetime, date
from pandas import Timestamp

from Strategies.SmallCapStrategy import SmallCapStrategy
from Strategies.ContinuousStrategy import ContinuousStrategy
from Strategies.BollingerBandStrategy import BollingerBandStrategy
from Strategies.FourPriceStrategy import FourPriceStrategy
from Strategies.MovingAverageStrategy import MovingAverageStrategy
from Strategies.FamaFrenchStrategy import FamaFrenchStrategy

# 创建自定义数据Feed，支持扩展财务字段
class CustomDataFeed(bt.feeds.PandasData):
    # 定义所有需要额外的字段
    lines = (
        'amount',           # 成交额
        'amplitude',        # 振幅
        'change_percent',   # 涨跌幅
        'change_amount',    # 涨跌额
        'turnover_rate',    # 换手率
        'total_market_value',# 总市值
        'circulating_market_value', # 流通市值
        'total_equity',     # 总股本
        'circulating_equity',# 流通股本
        'pe_ttm',           # 动态市盈率
        'pe_static',        # 静态市盈率
        'pb_ratio',         # 市净率
        'peg_ratio',        # PEG比率
        'pcf_ratio',        # 市现率
        'ps_ratio',         # 市销率
    )
    
    # 映射pandas DataFrame的列名到Backtrader的字段
    params = (
        ('datetime', 'time_point'),          # 日期字段
        ('open', 'open'),              # 开盘价
        ('high', 'high'),              # 最高价
        ('low', 'low'),                # 最低价
        ('close', 'close'),            # 收盘价
        ('volume', 'volume'),          # 成交量
        ('amount', -1),          # 成交额
        ('amplitude', -1),    # 振幅
        ('change_percent', -1), # 涨跌幅
        ('change_amount', -1),   # 涨跌额
        ('turnover_rate', -1),   # 换手率
        ('total_market_value', -1), # 总市值
        ('circulating_market_value', -1), # 流通市值
        ('total_equity', -1),     # 总股本
        ('circulating_equity', -1), # 流通股本
        ('pe_ttm', -1),          # 动态市盈率
        ('pe_static', -1),    # 静态市盈率
        ('pb_ratio', -1),      # 市净率
        ('peg_ratio', -1),    # PEG比率
        ('pcf_ratio', -1),    # 市现率
        ('ps_ratio', -1),      # 市销率
        ('openinterest', -1), # 持仓兴趣
    )


# 策略结果分析
class StrategyAnalyzer:
    """策略基类，提供计算策略明细、汇总、结果数据"""
    def __init__(self,
                 strategy_result,
                 strategy_configs:dict,
                 start_time:Timestamp,
                 end_time:Timestamp):
        
        self.strategy_name = strategy_configs['strategy']
        self.strategy_params = strategy_configs
        
        self.bt_start_time = start_time
        self.bt_end_time = end_time
        
        # 确保使用传入实例的类名和参数生成策略编码
        self.strategy_code = self._generate_strategy_code()
        
        # 策略结果
        self.strategy = strategy_result
        self.transactions = self.strategy.analyzers.transactions.get_analysis()
        self.returns = self.strategy.analyzers.returns.get_analysis()
        self.drawdown = self.strategy.analyzers.drawdown.get_analysis()
        self.sharpe = self.strategy.analyzers.sharpe.get_analysis()
        # 策略结果数据
        self.trade_records = []
        self.baseline_df = pd.DataFrame(columns=[])
        self.detail_df = pd.DataFrame(columns=[])
        self.summary_df = pd.DataFrame(columns=[])
        self.result_df = pd.DataFrame(columns=[])

        # 计算结果保留小数
        self.decimal_digits = 4

    def _generate_strategy_code(self):
        """使用类名+策略参数+回测时间生成唯一ID"""
        param_str = json.dumps(self.strategy_params, indent=4)
        hash_input = f"{self.strategy_name}_{param_str}_{self.bt_start_time}_{self.bt_end_time}"
        return xxhash.xxh64(hash_input.encode('utf-8')).hexdigest()

    def _set_baseline(self, df: pd.DataFrame):
        """设置基准数据
        
        Args:
            df: 输入的数据框
            start_time: 开始时间，格式如'2025-01-01'，可选
            end_time: 结束时间，格式如'2025-01-01'，可选
        """
        # 创建基准数据框，保留date列
        self.baseline_df = df.copy()
        self.baseline_df['time_point'] = pd.to_datetime(self.baseline_df['time_point'],format='%Y-%m-%d')
        
        # 如果同时提供了开始和结束时间，则进行时间段筛选
        if self.bt_start_time is not None and self.bt_end_time is not None:
            self.baseline_df = self.baseline_df[
                (self.baseline_df['time_point'] >= self.bt_start_time) & 
                (self.baseline_df['time_point'] <= self.bt_end_time)
            ]

    def get_strategy_details(self):
        """获取策略明细(每日每股多操作记录)"""
        """解析交易记录字典为标准格式"""
        for date, trans_dict in self.transactions.items():
            for t in trans_dict:
                self.trade_records.append({
                    "strategy_code":self.strategy_code,
                    "strategy_name":self.strategy_name,
                    'time_point': date,
                    'stock_code': t[3],
                    'close': t[1],
                    'size':t[0],
                    'value': t[4]
                })

        if not self.trade_records:
            self.trade_records.append({
                "strategy_code":self.strategy_code,
                "strategy_name":self.strategy_name,
                'time_point': self.bt_end_time,
                'stock_code': '--',
                'close': 0.0,
                'size':0.0,
                'value': 0.0
            })
        # 保存数据
        self.detail_df = pd.DataFrame(self.trade_records).round(self.decimal_digits)

    def get_strategy_summary(self):
        """获取策略汇总信息（按日汇总收益情况）"""
        if self.detail_df.empty:
            raise ValueError("Strategy detail dataframe is empty. Please generate detail data first.")
        records = self.strategy.records.copy()
        # records = self.trade_records.copy()
        
        records_df = pd.DataFrame(records).sort_values('time_point')
        records_df['time_point'] = pd.to_datetime(records_df['time_point'])
        records_df['strategy_code'] = self.strategy_code
        records_df['strategy_name'] = self.strategy_name
        records_df = records_df[['strategy_code','strategy_name']+[col for col in records_df.columns.tolist() if col not in ['strategy_code','strategy_name']]]
        
        # 计算策略收益率（百分比）
        records_df['return_rate'] = round(records_df['total_asset'].pct_change() * 100, self.decimal_digits).fillna(0.0)

        # 计算基准收益和超额收益（如果基准数据存在）
        if not self.baseline_df.empty:
            # 处理基准数据
            baseline = self.baseline_df[['time_point', 'close']].copy()
            baseline = baseline.sort_values('time_point')
            
            # 计算基准收益率（百分比）
            baseline['baseline_return_rate'] = round(baseline['close'].pct_change() * 100, self.decimal_digits).fillna(0.0)
            
            # 合并策略与基准数据
            records_df = records_df.merge(baseline[['time_point', 'baseline_return_rate']], on='time_point', how='left')
            # 计算超额收益率（百分比）
            records_df['excess_return_rate'] = round(records_df['return_rate'] - records_df['baseline_return_rate'], self.decimal_digits)

            # 计算策略净值和基准净值（累计计算方式）
            # 第一天净值为1.0000，后续每天根据收益率累乘计算
            records_df['total_net_value'] = round((1 + records_df['return_rate']/100).cumprod(), self.decimal_digits) - 1
            records_df['baseline_net_value'] = round((1 + records_df['baseline_return_rate']/100).cumprod(), self.decimal_digits) - 1
            # 确保第一天净值为1.0000
            if not records_df.empty:
                records_df.loc[records_df.index[0], 'total_net_value'] = 0.0000
                records_df.loc[records_df.index[0], 'baseline_net_value'] = 0.0000
            
        else:
            records_df['baseline_return_rate'] = 0.0
            # 计算超额收益率（百分比）
            records_df['excess_return_rate'] = round(records_df['return_rate'] - records_df['baseline_return_rate'], self.decimal_digits)
            # 计算策略净值和基准净值（累计计算方式）
            records_df['total_net_value'] = round((1 + records_df['return_rate']).cumprod(), self.decimal_digits) - 1 
           
   
            if not records_df.empty:
                records_df.loc[records_df.index[0], 'total_net_value'] = 0.0000

        
        self.summary_df = records_df.round(self.decimal_digits)

    def get_strategy_result(self):
        """获取策略结果，计算整个时间段的各项评价指标"""
        # 确保summary_df已生成
        if self.summary_df.empty:
            raise ValueError("Strategy summary dataframe is empty. Please generate summary data first.")

        # 计算总收益率（从Returns分析器获取总回报并转换为百分比）
        total_return_rate = self.returns.get('rtot', 0) * 100
        
        # 计算最大回撤（从DrawDown分析器获取最大回撤为百分比）
        max_drawdown = self.drawdown.get('max', {}).get('drawdown', 0.0000)
        
        # 计算夏普比率（从SharpeRatio分析器获取）
        sharpe_ratio = self.sharpe.get('sharperatio', 0.0000)

        # 日收益率
        daily_returns = self.summary_df['return_rate'].tolist()
        # 计算胜率（正收益天数/总天数）
        win_days = len([r for r in daily_returns if r > 0]) if daily_returns else 0
        total_days = len(daily_returns) if daily_returns else 0
        win_rate = (win_days / total_days * 100) if total_days > 0 else 0
        profit2loss = total_return_rate / max_drawdown if max_drawdown != 0 else 0
        
        # 获取基准收益率和超额收益率（如果存在）
        baseline_code = '--'
        baseline_total_return = 0.0
        excess_total_return = 0.0
        
        baseline_code = self.baseline_df['code'].iloc[0] if len(self.baseline_df) > 0 else '--'
            
        # 获取最后一天的基准收益率和超额收益率
        baseline_total_return = self.summary_df.iloc[-1]['baseline_return_rate'] if len(self.baseline_df) > 0 else 1.0
        excess_total_return = total_return_rate - baseline_total_return
        
        # 获取开始和结束时间点
        start_time = self.summary_df['time_point'].min() if not self.summary_df.empty else None
        end_time = self.summary_df['time_point'].max() if not self.summary_df.empty else None
        
        # 保留指定小数位数
        result = {
            'strategy_code': self.strategy_code,
            'strategy_name': self.strategy_name,
            'baseline_code': baseline_code,
            'start_time': start_time,
            'end_time': end_time,
            'return_rate': total_return_rate,
            'baseline_return_rate': baseline_total_return,
            'excess_return_rate': excess_total_return,
            'max_drawdown': max_drawdown,
            'sharpe': sharpe_ratio, 
            'win_rate': win_rate,
            'profit2loss_ratio': profit2loss,
        }
        self.result_df = pd.DataFrame([result]).round(self.decimal_digits)
# 回测运行函数
def run_backtest(data_df:pd.DataFrame, 
                 baseline_df:pd.DataFrame,
                 backtest_configs:list,):
    """运行多策略回测"""
    details_lst = []
    summaries_lst = []
    results_lst = []
    
    # 准备数据，确保与generate_sample_data格式匹配
    data_df['time_point'] = pd.to_datetime(data_df['time_point'],format='%Y-%m-%d')
    if baseline_df is not None and not baseline_df.empty:
        baseline_df['time_point'] = pd.to_datetime(baseline_df['time_point'],format='%Y-%m-%d')

    unique_codes = data_df['stock_code'].unique()
    total_strategies = len(backtest_configs)
    
    # 遍历所有策略配置
    for config_idx, config in enumerate(backtest_configs, 1):
        # 准备策略参数
        strategy_name = config.get('strategy', '')
        strategy_params = config.get('strategy_params', {})
        # 准备测试参数
        initial_cash = config['test_params'].get('initial_cash', 1000000)
        commission = config['test_params'].get('commission', 0.0001)
        start_date = config['test_params'].get('start_date',None)
        end_date = config['test_params'].get('end_date',None)
        baseline_code = config['test_params'].get('baseline_code','000300.SH')
        if not start_date:
            start_date = data_df['time_point'].min()
        else:
            start_date = pd.to_datetime(start_date, '%Y-%m-%d')

        if not end_date:
            end_date = data_df['time_point'].max()
        else:
            end_date = pd.to_datetime(end_date, '%Y-%m-%d')

        # 应用时间范围过滤
        print(f"===== 处理策略 {config_idx}/{total_strategies}：{strategy_name} =====")
        try:
            # 应用时间范围过滤
            time_filtered_df = data_df[(data_df['time_point'] >= start_date) & (data_df['time_point'] <= end_date)].copy()
            if time_filtered_df.empty:
                print(f" 策略 {strategy_name} 无符合时间范围的数据，跳过回测")
                continue
            try:
                # 使用策略工厂获取策略类
                strategy_class = globals().get(strategy_name)
                if not strategy_class or not isinstance(strategy_class, type):
                    raise ValueError(f"找不到类: {strategy_name}")
            except Exception as e:
                print(f" 策略 {strategy_name} 创建失败: {e}")
                continue
                    
            # 创建Cerebro引擎
            cerebro = bt.Cerebro()
            # 添加策略
            cerebro.addstrategy(strategy_class, **strategy_params)
            
            # 添加股票数据，适配generate_sample_data生成的格式
            print(f"正在加载 {len(unique_codes)} 只股票数据...")
            for code in unique_codes:
                code_data = time_filtered_df[time_filtered_df['stock_code'] == code].copy()
                code_data = code_data.sort_values('time_point')
                
                # 使用灵活数据源类创建数据源
                data = CustomDataFeed(
                    dataname=code_data,
                )
                data.name = code
                cerebro.adddata(data)
                
            # 设置初始资金和佣金
            cerebro.broker.setcash(initial_cash)
            cerebro.broker.setcommission(commission)
            # 添加分析器 - 交易记录分析器
            cerebro.addanalyzer(bt.analyzers.Transactions, _name='transactions')
            cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
            cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
            cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe', timeframe=bt.TimeFrame.Days)

            # 执行回测并获取结果
            # 运行回测
            print("开始回测...")
            results = cerebro.run()
            strategy = results[0]

            # 收集结果
            strategy_analyzer = StrategyAnalyzer(strategy,
                                                 config,
                                                 start_date,
                                                 end_date)
            try:
                if baseline_df is not None and not baseline_df.empty:
                    filtered_baseline_df = baseline_df[baseline_df['code'] == baseline_code].copy()
                    strategy_analyzer._set_baseline(filtered_baseline_df)
                else:
                    print(f"策略 {strategy_name} 无对应baseline数据")
            except Exception as e:
                print(f"策略 {strategy_name} 设置baseline数据失败：{e}")
            try:
                strategy_analyzer.get_strategy_details()
            except Exception as e:
                print(f"策略 {strategy_name} 获取明细记录失败：{e}")
            try:
                strategy_analyzer.get_strategy_summary()
            except Exception as e:
                print(f"策略 {strategy_name} 获取汇总记录失败：{e}")
            try:
                strategy_analyzer.get_strategy_result()
            except Exception as e:
                print(f"策略 {strategy_name} 获取结果记录失败：{e}")
            detail = strategy_analyzer.detail_df.copy()
            summary = strategy_analyzer.summary_df.copy()
            result = strategy_analyzer.result_df.copy()

            print(f"策略ID: {result['strategy_code']}")
            if not detail.empty:
                details_lst.append(detail)
                print(f"[成功] 回测完成，获取明细记录 {len(detail)} 条")
            if not summary.empty:
                summaries_lst.append(summary)
                print(f"[成功] 回测完成，获取汇总记录 {len(summary)} 条")
            if not result.empty:
                results_lst.append(result)
                print(f"[成功] 回测完成，策略收益{result['return_rate'].iloc[0]},最大回撤{result['max_drawdown'].iloc[0]}")
                
        except Exception as e:
            print(f"[失败] 策略 {strategy_name} 回测失败: {str(e)}")
            continue
    
    # 合并所有结果
    try:
        combined_details = pd.concat(details_lst, ignore_index=True)
        combined_summaries = pd.concat(summaries_lst,ignore_index=True)
        combined_results = pd.concat(results_lst, ignore_index=True)
    except Exception as e:
        raise ValueError(f"回测结果有关键数据全为空err:{str(e)},please check your config")
    
    print(f"\n所有策略处理完成，共成功运行 {combined_results.shape[0]}/{total_strategies} 个策略")
    return combined_details, combined_summaries, combined_results
