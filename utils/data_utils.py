import pandas as pd
import numpy as np
from sqlalchemy import create_engine, URL
def get_engine(db_user
               ,db_pass
               ,db_host
               ,db_port
               ,db_database
               ,connect_args):
    try:
        engine = create_engine(
            URL.create(
                drivername="mysql+pymysql",
                username=db_user,
                password=db_pass,
                host=db_host,
                port=db_port,
                database=db_database,
            ),
            connect_args=connect_args,
        )
    except Exception as e:
        print(e)
        return None
    return engine

# 生成测试数据
def generate_sample_data(start_date='2025-01-01',end_date='2025-05-31'):
    dates = pd.date_range(start=start_date, end=end_date)
    stocks = [f'{i:06d}' for i in range(30)]
    stock_data = []
    
    for code in stocks:
        stock_price = np.random.uniform(10, 100)
        stock_market_cap = np.random.uniform(50, 200)
        
        for date in dates:
            stock_price *= 1 + np.random.normal(0, 0.01)
            stock_market_cap *= 1 + np.random.normal(0, 0.005)
            
            stock_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'stock_code': code,
                'open': round(stock_price * np.random.uniform(0.98, 1.02), 2),
                'high': round(stock_price * np.random.uniform(1.01, 1.03), 2),
                'low': round(stock_price * np.random.uniform(0.97, 0.99), 2),
                'close': round(stock_price, 2),
                'volume': np.random.randint(10000, 100000),
                'total_market_value': round(stock_market_cap, 2)
            })
    

    index_data = []
    index_price = np.random.uniform(10, 100)
    for date in dates:      
        index_price *= 1 + np.random.normal(0, 0.005)
        index_data.append({
            'code': '000300.SH',
            'name': '沪深300',
            'date': date.strftime('%Y-%m-%d'),
            'open': round(index_price * np.random.uniform(0.995, 1.005), 2),
            'high': round(index_price * np.random.uniform(1.005, 1.01), 2),
            'low': round(index_price * np.random.uniform(0.99, 0.995), 2),
            'close': round(index_price, 2),
            'amount': np.random.randint(5000000, 10000000)
        })
    return pd.DataFrame(stock_data),pd.DataFrame(index_data)

# 生成真实数据
def get_br_online_data(start_time=None, end_time=None, stock_codes=[], engine=None):
    # 处理股票代码条件
    if stock_codes:
        # TiDB中字符串列表需要用单引号包裹，并用逗号分隔
        quoted_codes = [f"'{code}'" for code in stock_codes]
        sql_stock_condition = f"stock_code IN ({','.join(quoted_codes)})"
    else:
        # 为空时不添加股票筛选条件（获取所有股票）
        sql_stock_condition = "1=1"  # 恒真条件，不影响其他筛选
    
    # 处理时间条件
    time_conditions = []
    if start_time:
        time_conditions.append(f"date >= '{start_time}'")
    if end_time:
        time_conditions.append(f"date <= '{end_time}'")
    
    # 组合时间条件
    if time_conditions:
        sql_time_condition = "AND ".join(time_conditions)
        full_time_condition = f"AND {sql_time_condition}"
    else:
        full_time_condition = ""  # 无时间条件
    
    # 构建股票历史交易数据SQL
    sql_code1 = f'''
    SELECT 
        * 
    FROM 
        stock_hist_trans_data
    WHERE
        {sql_stock_condition}
        {full_time_condition}
    ORDER BY 
        date ASC,
        stock_code ASC
    '''

    # 构建指数数据SQL（沪深300）
    # 处理指数的时间条件
    index_time_conditions = []
    if start_time:
        index_time_conditions.append(f"date >= '{start_time}'")
    if end_time:
        index_time_conditions.append(f"date <= '{end_time}'")
    
    index_time_clause = ""
    if index_time_conditions:
        index_time_clause = "AND " + "AND ".join(index_time_conditions)
    
    sql_code2 = f'''
    SELECT 
        * 
    FROM 
        stock_index_daily_info
    WHERE
        code = '000300.SH'
        {index_time_clause}
    '''
    
    # 执行查询（假设engine是可用的数据库连接引擎）
    try:
        # 获取股票数据
        df_stock = pd.read_sql(sql_code1, engine) if engine else None
        # 获取指数数据
        df_index = pd.read_sql(sql_code2, engine) if engine else None
        return df_stock, df_index
    except Exception as e:
        print(f"查询TiDB时发生错误: {str(e)}")
        print(f"股票数据SQL: {sql_code1}")
        print(f"指数数据SQL: {sql_code2}")
        return None, None
