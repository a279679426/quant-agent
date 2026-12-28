import pandas as pd
from factor import MA, MACD, ContinuousMomentum, CondFactor
from typing import List, Dict, Tuple, Any
import numpy as np
from tqdm import tqdm
from scipy import stats

from factor import FACTOR_MAP
import warnings

warnings.filterwarnings("ignore")
def run_factors(
    data_df: pd.DataFrame,
    configs: List[Dict[str, Any]],
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    根据因子配置批量计算因子值和指标，返回合并后的detail和summary
    新增tqdm进度条显示处理进度
    """
    # 初始化结果容器
    factor_detail_list = []
    factor_summary_list = []
    
    # 使用tqdm创建进度条，total为因子总数
    for config in tqdm(configs, desc="计算因子进度", unit="个因子"):
        # 解析配置
        factor = config['factor']
        factor_params = config.get('factor_params', {})
        metric_params = config.get('metric_params', {})
        
        # 验证因子类是否存在
        if factor not in FACTOR_MAP:
            raise ValueError(f"未定义的因子类: {factor}")
        
        # 1. 创建因子实例
        try:
            factor_instance = FACTOR_MAP[factor](** factor_params)
        except Exception as e:
            raise RuntimeError(f"因子{factor}实例化失败: {str(e)}")
        
        # 2. 计算因子值（detail）
        try:
            factor_res = factor_instance.factor_cal(data_df)

            if factor_detail_list == []:
                factor_detail_list.append(factor_res[[factor_instance.time_col, factor_instance.stock_col]])
            factor_detail_list.append(factor_res[[factor_instance.result_col]])
        except Exception as e:
            raise RuntimeError(f"因子{factor}计算失败: {str(e)}")

        # 3. 计算因子指标（summary）
        try:
            metric = factor_instance.perform_metric_cal(
                factor_df=factor_res,
                split_interval=metric_params.get('split_interval', '1M'),
            )
            # 为指标添加因子标识，便于区分
            metric={'factor_name': factor, 'factor_params': str(factor_params), **metric}
            
        except Exception as e:
            raise RuntimeError(f"因子{factor}指标计算失败: {str(e)}")
        

        factor_summary_list.append(metric)
    
    # 转换为DataFrame
    factor_detail = pd.concat(factor_detail_list, axis=1)
    factor_summary = pd.DataFrame(factor_summary_list)
    
    return factor_detail, factor_summary
