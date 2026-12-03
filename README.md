# RSI Divergence & Fractal Backtesting Tool

## Project Overview

This project is a Python-based tool for researching and backtesting a technical trading strategy based on RSI divergence and fractal price patterns.

The tool connects to MetaTrader 5, retrieves historical market data, identifies potential bullish and bearish divergence signals, and evaluates their historical performance under different Risk-to-Reward Ratio (RRR) configurations.

The purpose of the project is to provide a structured and repeatable way to examine trading signals across multiple financial instruments.

## Instruments and Historical Data

The current configuration includes four instruments:

- NDX100
- US30
- GER30
- XAUUSD

Historical data is retrieved directly from MetaTrader 5.

**Data configuration:**
- Timeframe: 15-minute candles (M15)
- Historical bars: up to 90,000 per instrument
- RSI period: 14

Instrument names may differ between brokers. Users may need to adjust the symbol list to match the names available in their MetaTrader 5 terminal.

## Strategy Logic

The strategy combines two technical analysis concepts:

### 1. RSI Divergence

The script calculates the Relative Strength Index (RSI) and compares consecutive price extremes with corresponding RSI values.

It identifies:

- Bullish divergence: price forms a lower low while RSI forms a higher low.
- Bearish divergence: price forms a higher high while RSI forms a lower high.

### 2. Fractal Confirmation

The script identifies local price highs and lows using a five-candle fractal pattern.

A minimum number of candles after the fractal is required before a potential entry is considered.

### 3. Risk Management and Trade Simulation

For each identified signal, the backtesting module calculates:

- Entry price
- Stop-loss level
- Take-profit level
- Spread adjustment
- Simulated slippage

The strategy is evaluated using three Risk-to-Reward Ratios:

- 1:2
- 1:3
- 1:4

The maximum holding period is limited to 500 candles.

## Backtesting Methodology

The tool processes historical M15 data and evaluates the identified trading signals.

For each instrument and RRR configuration, it calculates:

- Number of detected signals
- Number of simulated trades
- Winning percentage (win rate)

The simulated intrabar price path is generated from historical OHLC candle data. Slippage is modelled using a random price adjustment.

These assumptions are intended for exploratory backtesting and should not be interpreted as a reproduction of actual market execution.

## Results

The repository includes a PDF document containing the backtesting results.

See:

**`Results.pdf`**

The results should be interpreted in the context of the historical data, broker specifications, and simulation assumptions described above.

## Requirements

- Python 3.x
- MetaTrader 5 desktop terminal
- A working MetaTrader 5 connection with access to the required historical data
- Python packages:
  - MetaTrader5
  - pandas
  - numpy

Install the required packages:

```bash
pip install MetaTrader5 pandas numpy
```

## How to Run

1. Install and open MetaTrader 5.
2. Log in to a trading account or data environment.
3. Make sure the required instruments are available in Market Watch.
4. Adjust the `SYMBOLS` list if your broker uses different instrument names.
5. Run the Python script:

```bash
python systematic_trading.py
```

The script prints the backtesting summary directly to the command line.

## Limitations

This project is an experimental research and backtesting tool.

- Historical performance does not guarantee future results.
- Intrabar price movements are approximated using OHLC data rather than historical real-tick sequences.
- Slippage is simulated randomly.
- Spread and execution assumptions may differ from actual broker conditions.
- Results may vary depending on the broker's historical data and instrument specifications.
- Further out-of-sample testing and validation are necessary before any real-world application.

## Project Purpose

The project demonstrates how Python-based automation can be used to structure, test, and evaluate a technical trading hypothesis across multiple financial instruments and risk-to-reward configurations.

It is intended for research, experimentation, and methodological evaluation — not as financial advice or a recommendation to trade.
