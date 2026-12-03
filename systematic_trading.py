import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from itertools import groupby

# ---------------- Настройки ----------------
SYMBOLS = ["NDX100", "US30", "GER30", "XAUUSD"]
TIMEFRAME = mt5.TIMEFRAME_M15
BARS = 90000

RSI_PERIOD = 14
MIN_BARS_BETWEEN_RSI = 5
MIN_BARS_AFTER_FRACTAL = 2  # минимум свечей после экстремума
MAX_SL_PCT = 0.001          # 0.5%
FRACTAL_BUFFER_PIPS = 1.0
SPREAD_PIPS = 1.0

MAX_HOLDING_BARS = 500
TICKS_PER_BAR = 50
SLIPPAGE_PIPS = 0.2

RRR_LIST = [2, 3, 4]

def get_pip_factor(symbol):
    info = mt5.symbol_info(symbol)
    if info is None:
        raise RuntimeError(f"No symbol info for {symbol}")

    if info.point == 0:
        raise RuntimeError(f"Invalid point for {symbol}")

    pip_factor = 1 / info.point
    return pip_factor


def pips_to_price(pips, pip_factor):
    return pips / pip_factor

# ---------------- RSI ----------------
def compute_rsi(series, period=RSI_PERIOD):
    delta = series.diff()
    up = delta.clip(lower=0)
    down = -delta.clip(upper=0)
    roll_up = up.ewm(alpha=1/period, adjust=False).mean()
    roll_down = down.ewm(alpha=1/period, adjust=False).mean()
    rs = roll_up / roll_down
    return 100 - 100 / (1 + rs)

# ---------------- Фракталы ----------------
def compute_fractals(df):
    df = df.copy()
    df["fractal_up"] = False
    df["fractal_down"] = False
    for i in range(2, len(df)-2):
        if (df['high'].iloc[i] > df['high'].iloc[i-1] and
            df['high'].iloc[i] > df['high'].iloc[i-2] and
            df['high'].iloc[i] > df['high'].iloc[i+1] and
            df['high'].iloc[i] > df['high'].iloc[i+2]):
            df.at[df.index[i], "fractal_up"] = True
        if (df['low'].iloc[i] < df['low'].iloc[i-1] and
            df['low'].iloc[i] < df['low'].iloc[i-2] and
            df['low'].iloc[i] < df['low'].iloc[i+1] and
            df['low'].iloc[i] < df['low'].iloc[i+2]):
            df.at[df.index[i], "fractal_down"] = True
    return df

# ---------------- Дивергенции ----------------
def find_divergences(df):
    df = df.copy()
    df['RSI'] = compute_rsi(df['close'])
    signals = []

    fractal_lows, fractal_highs = [], []
    rsi_lows, rsi_highs = [], []

    for i in range(2, len(df)-2):
        # Бычья дивергенция
        if df['fractal_down'].iloc[i]:
            fractal_lows.append(i)
            rsi_lows.append(i)
            if len(rsi_lows) >= 2:
                p1, p2 = rsi_lows[-2], rsi_lows[-1]
                if p2 - p1 < MIN_BARS_BETWEEN_RSI:
                    continue
                price_ok = df['low'].iloc[i] < df['low'].iloc[fractal_lows[-2]]
                rsi_ok = df['RSI'].iloc[p2] > df['RSI'].iloc[p1]
                if price_ok and rsi_ok:
                    entry_idx = i + MIN_BARS_AFTER_FRACTAL
                    if entry_idx >= len(df):
                        continue
                    stop_price = df['low'].iloc[i] - pips_to_price(FRACTAL_BUFFER_PIPS, get_pip_factor(SYMBOLS[0]))
                    if abs(df['close'].iloc[entry_idx] - stop_price) / df['close'].iloc[entry_idx] <= MAX_SL_PCT:
                        signals.append({'type':'long','entry_idx':entry_idx,'fract_idx':i})

        # Медвежья дивергенция
        if df['fractal_up'].iloc[i]:
            fractal_highs.append(i)
            rsi_highs.append(i)
            if len(rsi_highs) >= 2:
                p1, p2 = rsi_highs[-2], rsi_highs[-1]
                if p2 - p1 < MIN_BARS_BETWEEN_RSI:
                    continue
                price_ok = df['high'].iloc[i] > df['high'].iloc[fractal_highs[-2]]
                rsi_ok = df['RSI'].iloc[p2] < df['RSI'].iloc[p1]
                if price_ok and rsi_ok:
                    entry_idx = i + MIN_BARS_AFTER_FRACTAL
                    if entry_idx >= len(df):
                        continue
                    stop_price = df['high'].iloc[i] + pips_to_price(FRACTAL_BUFFER_PIPS, get_pip_factor(SYMBOLS[0]))
                    if abs(df['close'].iloc[entry_idx] - stop_price) / df['close'].iloc[entry_idx] <= MAX_SL_PCT:
                        signals.append({'type':'short','entry_idx':entry_idx,'fract_idx':i})

    return signals

# ---------------- Бэктест с тиками ----------------
def backtest(df, signals, rrr, symbol):
    pip_factor = get_pip_factor(symbol)
    results = []

    for s in signals:
        idx = s['entry_idx']
        entry = df['close'].iloc[idx]
        fract_idx = s['fract_idx']

        if s['type'] == 'long':
            entry_price = entry + pips_to_price(SPREAD_PIPS/2, pip_factor)
            stop = df['low'].iloc[fract_idx] - pips_to_price(FRACTAL_BUFFER_PIPS, pip_factor) - pips_to_price(SPREAD_PIPS/2, pip_factor)
            take = entry_price + (entry_price - stop) * rrr
        else:
            entry_price = entry - pips_to_price(SPREAD_PIPS/2, pip_factor)
            stop = df['high'].iloc[fract_idx] + pips_to_price(FRACTAL_BUFFER_PIPS, pip_factor) + pips_to_price(SPREAD_PIPS/2, pip_factor)
            take = entry_price - (stop - entry_price) * rrr

        pnl_hit = None
        for i in range(idx, min(idx + MAX_HOLDING_BARS, len(df))):
            ticks = list(np.linspace(df['open'].iloc[i], df['low'].iloc[i], TICKS_PER_BAR//2))
            ticks += list(np.linspace(df['low'].iloc[i], df['high'].iloc[i], TICKS_PER_BAR//2))
            ticks += [df['close'].iloc[i]]

            for price in ticks:
                price_adj = price + np.random.uniform(-pips_to_price(SLIPPAGE_PIPS, pip_factor), pips_to_price(SLIPPAGE_PIPS, pip_factor))
                if s['type'] == 'long':
                    if price_adj >= take:
                        pnl_hit = 'win'
                        break
                    if price_adj <= stop:
                        pnl_hit = 'loss'
                        break
                else:
                    if price_adj <= take:
                        pnl_hit = 'win'
                        break
                    if price_adj >= stop:
                        pnl_hit = 'loss'
                        break
            if pnl_hit is not None:
                break
        if pnl_hit is None:
            pnl_hit = 'loss'
        results.append(pnl_hit)

    total = len(results)
    wins = results.count('win')
    winrate = wins / total * 100 if total > 0 else 0
    return winrate, total

# ---------------- MAIN ----------------
def main():
    print("MAIN STARTED")
    if not mt5.initialize():
        raise RuntimeError("No connection")

    for symbol in SYMBOLS:
        rates = mt5.copy_rates_from_pos(symbol, TIMEFRAME, 0, BARS)
        if rates is None or len(rates) == 0:
            print(f"No data for {symbol}")
            continue

        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        df.set_index('time', inplace=True)
        df = df[['open','high','low','close','tick_volume']]

        df = compute_fractals(df)
        df['RSI'] = compute_rsi(df['close'])

        signals = find_divergences(df)
        print(f"{symbol}: Signals {len(signals)}")

        for rrr in RRR_LIST:
            winrate, total = backtest(df, signals, rrr, symbol)
            print(f"{symbol} | RRR={rrr} | Deals={total} | WinRate={winrate:.2f}%")

    mt5.shutdown()

if __name__ == "__main__":
    main()
