# Quant Agent · Synthetic Backtests

[简体中文](README.md) · **English** · [Project details](https://a279679426.github.io/en/quant-agent.html)

## How can I run a moving-average backtest in Backtrader using synthetic prices?

Explore how a strategy brief becomes a Backtrader configuration. Run on synthetic data first and change one strategy parameter at a time.

```mermaid
flowchart LR
  A["Strategy config"] --> B["Synthetic data"] --> C["Backtrader"] --> D["Results"]
```

## Quick start

Run from the project root in a Python 3.11 or 3.12 virtual environment. The default entry generates synthetic prices and disables database writes.

```sh
python -m pip install -r requirements.txt
python src/main.py
```

Read `config/backtest_configs_example.yaml` to understand the strategy fields. The prompts separate intent, time extraction and explanation. Assemble them as needed.

## Usage notes

Python 3.13 compiled the source tree. Running the backtest still requires the documented environment and dependencies.

Inspect the API locally with `python -m uvicorn api.app_fastapi:app --host 127.0.0.1`. Database paths can overwrite tables. Use an isolated environment and treat simulated results as research output.

## Files and resources

[src/main.py](src/main.py) · [config/backtest_configs_example.yaml](config/backtest_configs_example.yaml) · [Strategies](Strategies) · [prompts](prompts) · [api/app_fastapi.py](api/app_fastapi.py)
