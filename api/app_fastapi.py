import sys
import os
import json
import tempfile
import pandas as pd
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Body
from fastapi.responses import JSONResponse
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

# 添加项目根目录到系统路径
sys.path.append(str(Path(__file__).parent.parent))

from utils.data_utils import get_br_online_data, get_engine, generate_sample_data
from utils.file_utils import load_config
from utils.backtest import run_backtest
from config.sql_conn_configs import DB_DATABASE, DB_HOST, DB_PORT, DB_USER, DB_PASS

# 创建FastAPI实例
app = FastAPI(title="量化策略回测API", version="1.0.0")

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {'csv', 'json', 'xlsx'}

# 检查文件扩展名是否允许
def allowed_file(filename: str) -> bool:
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# 定义回测请求的Pydantic模型
class BacktestRequest(BaseModel):
    dataset: str = "test"
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    stock_codes: List[str] = []
    backtest_config: List[Dict[str, Any]] = []
    save_to_db: bool = False

@app.post("/api/backtest/file")
async def backtest_with_file(
    file: UploadFile = File(...),
    start_time: str = Query(default="2024-01-01", description="回测开始时间"),
    end_time: str = Query(default="2025-06-30", description="回测结束时间"),
    config_path: str = Query(default="./config/backtest_configs.yaml", description="回测配置文件路径"),
    save_to_db: bool = Query(default=False, description="是否保存结果到数据库")):
    """通过上传文件进行回测"""
    try:
        # 检查文件扩展名
        if not allowed_file(file.filename):
            raise HTTPException(status_code=400, detail="不支持的文件格式")
        
        # 保存上传的文件到临时目录
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, file.filename)
        
        # 保存文件内容
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # 读取文件数据
        if file.filename.endswith('.csv'):
            stock_data = pd.read_csv(file_path)
        elif file.filename.endswith('.xlsx'):
            stock_data = pd.read_excel(file_path)
        elif file.filename.endswith('.json'):
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                stock_data = pd.DataFrame(data)
        else:
            raise HTTPException(status_code=400, detail="不支持的文件格式")
        
        # 处理日期列
        if 'date' in stock_data.columns:
            stock_data.rename(columns={'date': 'time_point'}, inplace=True)
        
        # 确保time_point是日期类型
        stock_data['time_point'] = pd.to_datetime(stock_data['time_point'])
        
        # 生成基准数据
        _, baseline_data = generate_sample_data(start_time, end_time)
        if 'date' in baseline_data.columns:
            baseline_data.rename(columns={'date': 'time_point'}, inplace=True)
        
        # 加载回测配置
        BACKTEST_CONFIGS = load_config(config_path)
        
        # 运行回测
        details_df, summary_df, results_df = run_backtest(
            data_df=stock_data,
            baseline_df=baseline_data,
            backtest_configs=BACKTEST_CONFIGS
        )
        
        # 格式化日期
        details_df['time_point'] = details_df['time_point'].apply(lambda x: x.strftime('%Y-%m-%d'))
        summary_df['time_point'] = summary_df['time_point'].apply(lambda x: x.strftime('%Y-%m-%d'))
        results_df['start_time'] = results_df['start_time'].apply(lambda x: x.strftime('%Y-%m-%d'))
        results_df['end_time'] = results_df['end_time'].apply(lambda x: x.strftime('%Y-%m-%d'))
        
        # 可选保存到数据库
        if save_to_db:
            engine = get_engine(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_DATABASE, connect_args={})
            details_df.to_sql(name='strategy_bt_detail_info', con=engine, if_exists='replace', index=False)
            summary_df.to_sql(name='strategy_bt_summary_info', con=engine, if_exists='replace', index=False)
            results_df.to_sql(name='strategy_bt_result_info', con=engine, if_exists='replace', index=False)
        
        # 返回JSON结果
        return JSONResponse({
            'code': 200,
            'message': '回测成功',
            'data': {
                'summary': summary_df.to_dict('records'),
                'results': results_df.to_dict('records')
            }
        })
        
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'服务器错误: {str(e)}')

@app.post("/api/backtest/json")
def backtest_with_json(request_data: BacktestRequest = Body(...)):
    """通过JSON字符串数组参数直接进行回测"""
    try:
        # 解包请求数据
        dataset = request_data.dataset
        start_time = request_data.start_time
        end_time = request_data.end_time
        stock_codes = request_data.stock_codes
        backtest_config = request_data.backtest_config
        save_to_db = request_data.save_to_db
        
        # 生成测试数据
        if dataset == 'BR':
            engine = get_engine(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_DATABASE, {})
            stock_data, baseline_data = get_br_online_data(start_time, end_time, stock_codes, engine)
        else:
            print(f'not found your dataset \'{dataset}\' using test dataset...')
            stock_data, baseline_data = generate_sample_data(start_time, end_time)
        
        # 处理日期列
        if 'date' in stock_data.columns:
            stock_data.rename(columns={'date':'time_point'}, inplace=True)
        if 'date' in baseline_data.columns:
            baseline_data.rename(columns={'date':'time_point'}, inplace=True)
        
        # 加载回测配置
        BACKTEST_CONFIGS = backtest_config
        
        # 运行回测
        details_df, summaries_df, results_df = run_backtest(
            data_df=stock_data,
            baseline_df=baseline_data,
            backtest_configs=BACKTEST_CONFIGS
        )
        
        # 格式化日期
        details_df['time_point'] = details_df['time_point'].apply(lambda x: x.strftime('%Y-%m-%d'))
        summaries_df['time_point'] = summaries_df['time_point'].apply(lambda x: x.strftime('%Y-%m-%d'))
        results_df['start_time'] = results_df['start_time'].apply(lambda x: x.strftime('%Y-%m-%d'))
        results_df['end_time'] = results_df['end_time'].apply(lambda x: x.strftime('%Y-%m-%d'))
        
        # 可选保存到数据库
        if save_to_db:
            engine = get_engine(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_DATABASE, connect_args={})
            details_df.to_sql(name='strategy_bt_detail_info', con=engine, if_exists='replace', index=False)
            summaries_df.to_sql(name='strategy_bt_summary_info', con=engine, if_exists='replace', index=False)
            results_df.to_sql(name='strategy_bt_result_info', con=engine, if_exists='replace', index=False)
        
        # 返回JSON结果
        return JSONResponse({
            'code': 200,
            'message': '回测成功',
            'data': {
                'summary': summaries_df.to_dict('records'),
                'results': results_df.to_dict('records')
            }
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'服务器错误: {str(e)}')

@app.get("/api/health")
def health_check():
    """健康检查接口"""
    return JSONResponse({
        'code': 200,
        'message': 'API服务运行正常'
    })

if __name__ == '__main__':
    import uvicorn
    # 启动FastAPI服务，监听5050端口
    uvicorn.run(app, host='127.0.0.1', port=5050)
