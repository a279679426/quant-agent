# -*- coding: utf-8 -*-
import sys
from pathlib import Path

# 添加项目根目录到系统路径
sys.path.append(str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
from utils.data_utils import generate_sample_data, get_br_online_data, get_engine
from utils.file_utils import load_config
from utils.backtest import run_backtest
from config.sql_conn_configs import DB_DATABASE, DB_HOST, DB_PORT, DB_USER, DB_PASS

def main(dataset='test',
         start_time='2024-01-01',
         end_time='2025-01-01',
         stock_codes=[],
         backtest_configs_file_path='./config/backtest_configs.yaml',
         save_to_db=False):
    # 读取数据
    print(f"正在加载数据...")
    # 生成测试数据
    if dataset == 'BR':
        engine = get_engine(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_DATABASE, {})
        stock_data, baseline_data = get_br_online_data(start_time, end_time, stock_codes, engine)
    else:
        stock_data, baseline_data = generate_sample_data(start_time, end_time)

    stock_data.rename(columns={'date':'time_point'},inplace=True)
    baseline_data.rename(columns={'date':'time_point'},inplace=True)

    print(f"生成策略数据: {len(stock_data)}条，基准数据: {len(baseline_data)}条")

    BACKTEST_CONFIGS = load_config(backtest_configs_file_path)
    # 运行回测（包含基准对比）
    details_df, summaries_df,results_df = run_backtest(
        data_df=stock_data,
        baseline_df=baseline_data,
        backtest_configs=BACKTEST_CONFIGS,
    )
    details_df['time_point'] = details_df['time_point'].apply(lambda x: x.strftime('%Y-%m-%d'))
    summaries_df['time_point'] = summaries_df['time_point'].apply(lambda x: x.strftime('%Y-%m-%d'))
    results_df['start_time'] = results_df['start_time'].apply(lambda x: x.strftime('%Y-%m-%d'))
    results_df['end_time'] = results_df['end_time'].apply(lambda x: x.strftime('%Y-%m-%d'))

    # 输出结果
    print("\n策略结果数据:")
    print(results_df)
    print("\n策略汇总数据:")
    print(summaries_df.head(30))

    if save_to_db:
        engine = get_engine(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_DATABASE, connect_args={})

        details_df.to_sql(name='strategy_bt_detail_info', con=engine, if_exists='replace', index=False)
        print(f"策略明细数据保存成功！共{details_df.shape[0]}行数据！")
        summaries_df.to_sql(name='strategy_bt_summary_info', con=engine, if_exists='replace', index=False)
        print(f"策略汇总数据保存成功！共{summaries_df.shape[0]}行数据！")
        results_df.to_sql(name='strategy_bt_result_info', con=engine, if_exists='replace', index=False)
        print(f"策略结果数据保存成功！共{results_df.shape[0]}行数据！")

    del details_df
    del summaries_df
    del results_df

if __name__ == '__main__':
    np.random.seed(7)
    main(dataset='test', save_to_db=False)
