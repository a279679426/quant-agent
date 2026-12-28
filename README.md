# 量化策略提示词与回测后端 / quant-agent

简体中文 · [English](README.en.md)

**用合成行情探索多种回测策略，配套提示词和 FastAPI 示例。**

Research strategy prompts and backtests using synthetic market data.

适合研究策略组合、参数和结果接口。

## 项目入口

[src/main.py](src/main.py)

## 当前范围

研究原型，默认使用模拟数据。

---

<!-- catalog-intro-end -->
## Quant Agent · 策略提示词与回测后端

保留策略意图提取、参数说明提示词与 Python 回测模块，支持用模拟行情研究多种策略。

Research strategy prompts and compare Backtrader strategies on synthetic data with optional local APIs.

## 查看一次回测的组成

- [提示词](prompts/) 包含需求改写、意图和时间提取、策略说明等片段。需要人工编排，未打包完整智能体平台。
- [策略](Strategies/) 包括均线、布林带、小市值和多因子等实现。
- [配置示例](config/backtest_configs_example.yaml) 展示如何组合策略和参数。[回测入口](src/main.py) 默认使用合成数据且不写数据库。

```sh
python -m pip install -r requirements.txt
python src/main.py
```

建议使用 Python 3.11 或 3.12 的独立环境。若要检查 API 定义，在根目录运行 `python -m uvicorn api.app_fastapi:app --host 127.0.0.1`，查看本机 /docs。另有 Flask 版本供对照。

数据库分支从系统环境读取 DB_HOST、DB_PORT、DB_USER、DB_PASS、DB_DATABASE，表结构及原始金融数据未附带。历史实现允许指定配置路径和覆盖数据库表，限本机隔离样例，勿接入生产库或公开服务。示例不提供交易建议。
