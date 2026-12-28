# -*- coding: utf-8 -*-
import sys
import os
import json
import tempfile
import requests
import json
import pandas as pd
from pathlib import Path
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename

# 添加项目根目录到系统路径
sys.path.append(str(Path(__file__).parent.parent))

from utils.data_utils import get_br_online_data, get_engine, generate_sample_data
from utils.file_utils import load_config
from utils.backtest import run_backtest
from config.sql_conn_configs import DB_DATABASE, DB_HOST, DB_PORT, DB_USER, DB_PASS

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()
app.config['ALLOWED_EXTENSIONS'] = {'csv', 'json', 'xlsx'}

# 检查文件扩展名是否允许
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/api/backtest/file', methods=['POST'])
def backtest_with_file():
    """通过上传文件进行回测"""
    try:
        # 检查是否有文件上传
        if 'file' not in request.files:
            return jsonify({'code': 400, 'message': '未上传文件'}), 400
            
        file = request.files['file']
        if file.filename == '':
            return jsonify({'code': 400, 'message': '未选择文件'}), 400
            
        if file and allowed_file(file.filename):
            # 保存上传的文件
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # 获取其他参数
            start_time = request.form.get('start_time', '2024-01-01')
            end_time = request.form.get('end_time', '2025-06-30')
            backtest_configs_path = request.form.get('config_path', './config/backtest_configs.yaml')
            save_to_db = request.form.get('save_to_db', 'false').lower() == 'true'
            
            # 读取文件数据
            if filename.endswith('.csv'):
                stock_data = pd.read_csv(file_path)
            elif filename.endswith('.xlsx'):
                stock_data = pd.read_excel(file_path)
            elif filename.endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    stock_data = pd.DataFrame(data)
            else:
                return jsonify({'code': 400, 'message': '不支持的文件格式'}), 400
            
            # 生成基准数据
            if 'date' in stock_data.columns:
                stock_data.rename(columns={'date': 'time_point'}, inplace=True)
            
            # 确保time_point是日期类型
            stock_data['time_point'] = pd.to_datetime(stock_data['time_point'])
            
            # 生成基准数据
            _, baseline_data = generate_sample_data(start_time, end_time)
            baseline_data.rename(columns={'date': 'time_point'}, inplace=True)
            
            # 加载回测配置
            BACKTEST_CONFIGS = load_config(backtest_configs_path)
            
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
            return jsonify({
                'code': 200,
                'message': '回测成功',
                'data': {
                    # 'details': details_df.to_dict('records'),
                    'summary': summary_df.to_dict('records'),
                    'results': results_df.to_dict('records')
                }
            })
        else:
            return jsonify({'code': 400, 'message': '不支持的文件格式'}), 400
            
    except Exception as e:
        return jsonify({'code': 500, 'message': f'服务器错误: {str(e)}'}), 500

@app.route('/api/backtest/json', methods=['POST'])
def backtest_with_json():
    """通过JSON字符串数组参数直接进行回测"""
    try:
        # 获取JSON数据
        data = request.get_json()
        if not data:
            return jsonify({'code': 400, 'message': '未提供JSON数据'}), 400
        dataset = data.get("dataset", "test")
        start_time = data.get("start_time", None)
        end_time = data.get("end_time", None)
        stock_codes = data.get("stock_codes", [])
        backtest_config = data.get("backtest_config", [])
        save_to_db = data.get("save_to_db", False)
        # 生成测试数据
        if dataset == 'BR':
            engine = get_engine(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_DATABASE, {})
            stock_data, baseline_data = get_br_online_data(start_time, end_time, stock_codes,engine)
        else:
            print(f'not found your dataset \'{dataset}\' using test dataset...')
            stock_data, baseline_data = generate_sample_data(start_time, end_time)
        if 'date' in stock_data.columns:
            stock_data.rename(columns={'date':'time_point'},inplace=True)
        if 'date' in baseline_data.columns:
            baseline_data.rename(columns={'date':'time_point'},inplace=True)
        
        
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
        json_res = jsonify({
            'code': 200,
            'message': '回测成功',
            'data': {
                # 'details': details_df.to_dict('records'),
                'summary': summaries_df.to_dict('records'),
                'results': results_df.to_dict('records')
            }
        })
        del details_df
        del summaries_df
        del results_df
        # 返回JSON结果
        return json_res
        
    except Exception as e:
        return jsonify({'code': 500, 'message': f'服务器错误: {str(e)}'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return jsonify({'code': 200, 'message': 'API服务运行正常'})


if __name__ == '__main__':
    # 启动Flask服务，监听5050端口
    app.run(host='127.0.0.1', port=5050, debug=False)
