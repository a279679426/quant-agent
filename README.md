# 量化策略提示词与回测

**简体中文** · [English](README.en.md) · [项目详情](https://a279679426.github.io/quant-agent.html)

## 不用行情接口，怎么用 Backtrader 跑均线策略？

从策略意图到参数配置，再到 Backtrader 回测。先用合成行情跑通均线等策略，逐项观察参数怎样改变结果。

```mermaid
flowchart LR
  A["策略配置"] --> B["合成行情"] --> C["Backtrader"] --> D["结果表"]
```

## 快速开始

使用 Python 3.11 或 3.12 的独立环境，从项目根目录运行。默认入口生成模拟行情，关闭数据库写入。

```sh
python -m pip install -r requirements.txt
python src/main.py
```

对照 `config/backtest_configs_example.yaml` 理解策略字段。提示词按意图、时间提取和策略解释拆分，需自行编排。

## 使用说明

Python 3.13 已通过 src 目录的语法编译检查。回测仍需按下方说明安装对应版本和依赖。

接口示例可用 `python -m uvicorn api.app_fastapi:app --host 127.0.0.1` 查看。数据库分支可能覆盖表，只在隔离环境中操作。模拟结果仅供研究。

## 相关文件

[src/main.py](src/main.py) · [config/backtest_configs_example.yaml](config/backtest_configs_example.yaml) · [Strategies](Strategies) · [prompts](prompts) · [api/app_fastapi.py](api/app_fastapi.py)
