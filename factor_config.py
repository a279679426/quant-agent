FACTOR_CONFIGS = [
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 12, 'slow_period': 26, 'signal_period': 9, 'multiply': 2.0, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 10, 'slow_period': 20, 'signal_period': 5, 'multiply': 1.5, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 15, 'slow_period': 30, 'signal_period': 10, 'multiply': 2.5, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 8, 'slow_period': 17, 'signal_period': 4, 'multiply': 1.0, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 20, 'slow_period': 40, 'signal_period': 15, 'multiply': 3.0, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 6, 'slow_period': 13, 'signal_period': 3, 'multiply': 1.2, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 14, 'slow_period': 28, 'signal_period': 7, 'multiply': 2.2, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 9, 'slow_period': 18, 'signal_period': 6, 'multiply': 1.8, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 16, 'slow_period': 32, 'signal_period': 8, 'multiply': 2.8, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MACD',
        'factor_params': {'fast_period': 5, 'slow_period': 34, 'signal_period': 12, 'multiply': 2.1, 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 3, 'ma_type': 'sma', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 7, 'ma_type': 'sma', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 30, 'ma_type': 'sma', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 60, 'ma_type': 'sma', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 180, 'ma_type': 'sma', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 3, 'ma_type': 'ema', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 7, 'ma_type': 'ema', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 30, 'ma_type': 'ema', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 60, 'ma_type': 'ema', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'MA',
        'factor_params': {'window': 180, 'ma_type': 'ema', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 3, 'mode': 'up', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 7, 'mode': 'up', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 10, 'mode': 'up', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 30, 'mode': 'up', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 3, 'mode': 'down', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 7, 'mode': 'down', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 10, 'mode': 'down', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
    {
        'factor': 'ContinuousMomentum',
        'factor_params': {'continuous_window': 30, 'mode': 'down', 'include_metadata': True},
        'metric_params': {'split_interval': '1M'}
    },
]
