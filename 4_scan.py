#@title 5. Download prices and scan
import yfinance as yf, warnings, time
warnings.filterwarnings("ignore")
results, failed = [], []
tickers = [s + ".NS" for s in SYMBOLS]
BATCH = 50
if SCAN_MODE == "Income trades":
    needed = sorted({INCOME_TRADES[t][0] for t in TRADES} | {e for t in TRADES for e in INCOME_TRADES[t][1]},
                    key=TF_ORDER.index)
else:
    needed = [TIMEFRAME] + ([HIGHER_TF_TREND] if HIGHER_TF_TREND != "None" else [])
sources = {SOURCE[tf] for tf in needed}
trend_dropped = 0

def keep_trend(df, tf, r):
    """Adds the trend of the scanned timeframe; False if REQUIRE_UPTREND and it is not up."""
    global trend_dropped
    if not REQUIRE_UPTREND:
        return True
    try:
        k = swing_bars(tf)
        st = get_structure(df, k)
        state = st["state"]
        if UPTREND_TYPE == "Swing + internal" and state == "up" and structure_trend(df, k)["state"] != "up":
            state = "up (internal down)"
        since = df.index[st["since"]].date() if st.get("since") is not None else "-"
    except Exception:
        state, since = "unknown", "-"
    r["Trend check"] = f"{tf}: " + (f"UP since {since}" if state == "up" else state.upper())
    if state != "up":
        trend_dropped += 1
        return False
    return True

def pick(data, t):
    df = data[t] if isinstance(data.columns, pd.MultiIndex) else data
    cols = ["Open", "High", "Low", "Close"] + (["Volume"] if "Volume" in df.columns else [])
    return df[cols].dropna(subset=["Open", "High", "Low", "Close"])

t0 = time.time()
for b in range(0, len(tickers), BATCH):
    chunk = tickers[b:b+BATCH]
    raw = {src: yf.download(chunk, period=src[1], interval=src[0], group_by="ticker",
                            auto_adjust=False, threads=True, progress=False) for src in sources}
    for t in chunk:
        if SCAN_MODE == "Income trades":
            try:
                dfs = {}
                for tf in needed:
                    try:
                        dfs[tf] = to_tf(pick(raw[SOURCE[tf]], t), tf)
                    except Exception:
                        pass
                if not dfs or all(d.empty for d in dfs.values()):
                    failed.append(t); continue
                for r in income_trades(t.replace(".NS", ""), dfs):
                    r["_dfs"] = dfs
                    if keep_trend(dfs[INCOME_TRADES[r["Trade"]][0]], INCOME_TRADES[r["Trade"]][0], r):
                        results.append(r)
            except Exception:
                failed.append(t)
            continue
        try:
            df = to_tf(pick(raw[SOURCE[TIMEFRAME]], t), TIMEFRAME)
            if df.empty:
                failed.append(t); continue
            if HIGHER_TF_TREND != "None":
                dfh = to_tf(pick(raw[SOURCE[HIGHER_TF_TREND]], t), HIGHER_TF_TREND)
                if not higher_tf_up(dfh, HIGHER_TF_TREND):
                    continue
            fn = {"Breakouts": breakout_scan, "New zones forming": forming_scan,
                  "Ready to break out": prebreakout_scan}.get(SCAN_MODE, analyse)
            r = fn(t.replace(".NS", ""), df, TIMEFRAME)
            if r and not keep_trend(df, TIMEFRAME, r):
                r = None
            if r:
                r["_df"] = df
                results.append(r)
        except Exception:
            failed.append(t)
    print(f"scanned {min(b+BATCH, len(tickers))}/{len(tickers)}  matches so far: {len(results)}")
print(f"\nDone in {time.time()-t0:.0f}s. " + (f"Income trades ({', '.join(TRADES)})" if SCAN_MODE == "Income trades" else f"{TIMEFRAME} {SCAN_MODE.lower()} scan")
      + (f" with {HIGHER_TF_TREND} uptrend filter" if HIGHER_TF_TREND != "None" and SCAN_MODE != "Income trades" else "")
      + f". Matches: {len(results)}. No data for {len(failed)} symbols."
      + (f" Dropped {trend_dropped} that were not in an uptrend on their timeframe." if REQUIRE_UPTREND else ""))