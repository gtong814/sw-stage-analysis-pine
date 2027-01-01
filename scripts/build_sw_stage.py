import json
from pathlib import Path
from datetime import datetime
import pandas as pd
import yfinance as yf

SMA_LEN = 30
CONTRACTION_LEN = 15
CONTRACTION_RATIO = 0.85
STRONG_STAGE2_PCT = 8.0
SLOPE_LOOKBACK = 4
VOL_LEN = 20
VOL_MULT = 1.5
SLOPE_RISING = 0.5
SLOPE_FALLING = -0.5

INTERVAL = "1d"
PERIOD = "1y"

ROBOTICS_CODES = [
    "03952","02590","02432","09880","00179","01651","02050","02692","00558","01286",
    "02525","00992","00068","02018","06600","01478","06810","01316","01415","00425",
    "02382","06088","09660","01810","02533","02498","00285","06682","00175","02015",
    "00697","01211","01157","00020","01882","09868","02252","02121","02675","03275",
    "00631","01392"
]

INSURANCE_CODES = [
    "00376","06060","02672","06963","01828","01339","00966","02328","02378","02318",
    "02628","00662","01471","02601","01299","81299","82318","02621","01336","01508",
    "00945","00222"
]

TRANSPORT_CODES = [
    "02169","00525","02643","00351","02866","01519","00598","01529","06198","00670",
    "02343","02588","09699","01308","02026","00753","01919","02510","02618","00316",
    "00062","01138","00293","00636","01199","00066","00077","00137","00306","00498",
    "00862","01055","01145","01292","01442","01606","01719","01732","01748","02129",
    "02130","02246","02482","02505",
    "02682","02880","03683","06119","06123","06936","08020","08035","08292","08430",
    "08482","08489","08502","08620","09680","03369","02057","00144","03399","00800",
    "02409","01848"
]

def to_yf_ticker(code_5: str) -> str:
    return f"{code_5[-4:]}.HK"

def calc_sw_stage(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < SMA_LEN + SLOPE_LOOKBACK + 5:
        return None
    close = df["Close"].astype(float)
    high = df["High"].astype(float)
    low = df["Low"].astype(float)
    vol = df["Volume"].astype(float)

    sma30 = close.rolling(SMA_LEN).mean()
    vol_sma = vol.rolling(VOL_LEN).mean()

    stage = 0
    prev_trend = 0
    prev_stage = 0
    prev_contracting = False

    rolling_high = high.rolling(CONTRACTION_LEN).max()
    rolling_low = low.rolling(CONTRACTION_LEN).min()
    rolling_range = rolling_high - rolling_low
    prior_range = rolling_range.shift(CONTRACTION_LEN)

    last_signal = ""
    for i in range(len(df)):
        s = sma30.iloc[i]
        ps = sma30.iloc[i - SLOPE_LOOKBACK] if i >= SLOPE_LOOKBACK else float("nan")
        c = close.iloc[i]
        valid_sma = pd.notna(s) and s != 0
        valid_slope = valid_sma and pd.notna(ps) and ps != 0
        slope = ((s - ps) / ps * 100.0) if valid_slope else None

        is_rising = valid_slope and slope > SLOPE_RISING
        is_falling = valid_slope and slope < SLOPE_FALLING
        is_flat = valid_slope and not is_rising and not is_falling
        above = valid_sma and c > s
        below = valid_sma and c < s

        prev_stage = stage
        if valid_sma:
            if stage in (2, 4):
                prev_trend = stage
            if is_falling and below:
                stage = 4
            elif is_rising and above:
                stage = 2
            elif is_flat or not valid_slope:
                if prev_trend == 2 or (stage == 2 and not is_rising):
                    stage = 3
                elif prev_trend == 4 or (stage == 4 and not is_falling) or stage == 0:
                    stage = 1
                elif stage == 3 and c < s * 0.90 and not is_rising:
                    stage = 1
            else:
                if above and not is_falling and stage == 1:
                    stage = 2
                elif below and not is_rising and stage == 3:
                    stage = 4

        pr = prior_range.iloc[i]
        rr = rolling_range.iloc[i]
        contracting = pd.notna(pr) and pr > 0 and rr < pr * CONTRACTION_RATIO

        if i == len(df) - 1:
            vs = vol_sma.iloc[i]
            vol_ok = pd.notna(vs) and vs > 0 and vol.iloc[i] > vs * VOL_MULT
            if prev_contracting and not contracting and c > rolling_high.iloc[i - 1] and above and not is_falling and vol_ok:
                last_signal = "BO"
            elif prev_contracting and not contracting and c < rolling_low.iloc[i - 1] and below and not is_rising and vol_ok:
                last_signal = "BD"
            elif prev_stage == 1 and stage == 2:
                last_signal = "S1→S2"
            elif prev_stage == 3 and stage == 4:
                last_signal = "S3→S4"
        prev_contracting = contracting

    last_close = float(close.iloc[-1])
    last_sma = float(sma30.iloc[-1]) if pd.notna(sma30.iloc[-1]) else None
    prev_sma = float(sma30.iloc[-1 - SLOPE_LOOKBACK]) if pd.notna(sma30.iloc[-1 - SLOPE_LOOKBACK]) else None
    slope_pct = ((last_sma - prev_sma) / prev_sma * 100.0) if (last_sma and prev_sma) else None
    dist_pct = ((last_close - last_sma) / last_sma * 100.0) if last_sma else None

    stage_label_map = {
        4: "第 4 階段 — 下跌",
        3: "第 3 階段 — 做頭",
        2: "第 2 階段 — 強勢上升" if (dist_pct is not None and dist_pct > STRONG_STAGE2_PCT) else "第 2 階段 — 上升",
        1: "第 1 階段 — 築底",
    }
    return {
        "close": round(last_close, 3),
        "stage": stage,
        "stage_label": stage_label_map.get(stage, "未定義"),
        "sma30": round(last_sma, 3) if last_sma is not None else None,
        "slope_pct": round(slope_pct, 2) if slope_pct is not None else None,
        "dist_pct": round(dist_pct, 2) if dist_pct is not None else None,
        "signal": last_signal,
    }

def main():
    hsbio_path = Path("docs/hsbio_constituents.json")
    if not hsbio_path.exists():
        hsbio_path = Path("hsbio_constituents.json")
    hsbio = json.loads(hsbio_path.read_text(encoding="utf-8"))
    hsbio_tickers = [c["yf_ticker"] for c in hsbio.get("constituents", [])]
    all_tickers = sorted(set(hsbio_tickers + [to_yf_ticker(c) for c in ROBOTICS_CODES + INSURANCE_CODES]))
    all_tickers = sorted(set(hsbio_tickers + [to_yf_ticker(c) for c in ROBOTICS_CODES + INSURANCE_CODES + TRANSPORT_CODES]))

    results = {}
    for t in all_tickers:
        try:
            df = yf.download(t, period=PERIOD, interval=INTERVAL, progress=False, auto_adjust=True)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            res = calc_sw_stage(df)
            if res:
                results[t] = res
        except Exception:
            continue

    out = {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "interval": INTERVAL,
        "data": results,
    }
    Path("docs/sw_stage_data.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(results)} tickers")

if __name__ == "__main__":
    main()
