#@title 3. Scanner logic
import numpy as np, pandas as pd

TF_ORDER = ["60 min", "75 min", "125 min", "240 min", "Daily", "Weekly", "Monthly", "Quarterly", "Half-yearly", "Yearly"]
INTRADAY = {"60 min": 60, "75 min": 75, "125 min": 125, "240 min": 240}
AUTO_SWING = {"60 min": 5, "75 min": 5, "125 min": 5, "240 min": 5,
              "Daily": 5, "Weekly": 3, "Monthly": 2, "Quarterly": 2, "Half-yearly": 1, "Yearly": 1}
# what to download for each timeframe: (yfinance interval, period)
SOURCE = {"Daily": ("1d", DAILY_HISTORY), "Weekly": ("1wk", "max"), "Monthly": ("1mo", "max"),
          "Quarterly": ("1mo", "max"), "Half-yearly": ("1mo", "max"), "Yearly": ("1mo", "max"),
          "60 min": ("60m", "730d"), "240 min": ("60m", "730d"), "75 min": ("5m", "60d"), "125 min": ("5m", "60d")}
CHART_BARS = {"60 min": 150, "75 min": 150, "125 min": 150, "240 min": 150, "Daily": 160, "Weekly": 130, "Monthly": 120, "Quarterly": 80, "Half-yearly": 60, "Yearly": 40}
DATE_FMT = {"60 min": "%d %b %H:%M", "75 min": "%d %b %H:%M", "125 min": "%d %b %H:%M", "240 min": "%d %b %H:%M",
            "Daily": "%d %b %y", "Weekly": "%d %b %y", "Monthly": "%b %Y", "Quarterly": "%b %Y",
            "Half-yearly": "%b %Y", "Yearly": "%Y"}

def swing_bars(tf):
    return SWING_BARS if SWING_BARS > 0 else AUTO_SWING[tf]

def intraday_tf(df, minutes):
    """Build NSE-session candles (from 09:15) of the given length from 5m / 60m data."""
    idx = df.index
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    d = df.copy(); d.index = idx
    mins = idx.hour * 60 + idx.minute - (9 * 60 + 15)
    d = d[(mins >= 0) & (mins < 375)]
    mins = mins[(mins >= 0) & (mins < 375)]
    key = [f"{dt:%Y%m%d}-{m // minutes:02d}" for dt, m in zip(d.index, mins)]
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    if "Volume" in d.columns:
        agg["Volume"] = "sum"
    out = d.groupby(key, sort=True).agg(agg)
    out.index = pd.DatetimeIndex(d.index.to_series().groupby(key, sort=True).first().values)
    return out.sort_index().dropna(subset=["Open", "High", "Low", "Close"])

def to_tf(df, tf):
    """Resample downloaded candles (daily / weekly / monthly) into the chosen timeframe."""
    cols = ["Open", "High", "Low", "Close"] + (["Volume"] if "Volume" in df.columns else [])
    df = df[cols].dropna(subset=["Open", "High", "Low", "Close"])
    if df.empty:
        return df
    if tf in INTRADAY:
        return intraday_tf(df, INTRADAY[tf])
    if tf in ("Daily", "Weekly"):
        return df
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    if "Volume" in df.columns:
        agg["Volume"] = "sum"
    idx = df.index
    if tf == "Monthly":
        key = idx.year * 100 + idx.month
    elif tf == "Quarterly":
        key = idx.year * 10 + (idx.month - 1) // 3
    elif tf == "Half-yearly":
        key = idx.year * 10 + (idx.month > 6)
    elif tf == "Yearly":
        key = idx.year
    else:
        return df
    out = df.groupby(key).agg(agg)
    out.index = df.index.to_series().groupby(key).first().values
    out.index = pd.DatetimeIndex(out.index)
    return out.dropna()

def atr_len(n_bars):
    return int(max(3, min(14, n_bars // 4)))

def atr(df, n=14):
    h, l, c = df["High"], df["Low"], df["Close"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()

def swings(df, k):
    """Swing highs/lows: highest/lowest bar with k bars on each side."""
    H, L = df["High"].values, df["Low"].values
    sh, sl = [], []
    for i in range(k, len(df) - k):
        if H[i] == H[i-k:i+k+1].max() and H[i] > H[i-k:i].max():
            sh.append(i)
        if L[i] == L[i-k:i+k+1].min() and L[i] < L[i-k:i].min():
            sl.append(i)
    return sh, sl

def alternating(df, sh, sl):
    """Merge swings into a strict high-low-high-low sequence (keep the most extreme of repeats)."""
    H, L = df["High"].values, df["Low"].values
    pts = sorted([(i, "H") for i in sh] + [(i, "L") for i in sl])
    out = []
    for i, t in pts:
        if out and out[-1][1] == t:
            j = out[-1][0]
            if (t == "H" and H[i] > H[j]) or (t == "L" and L[i] < L[j]):
                out[-1] = (i, t)
        else:
            out.append((i, t))
    return out

def structure_trend(df, k):
    """Read trend from the first candle: flips only on a break of the last confirmed swing."""
    sh, sl = swings(df, k)
    seq = alternating(df, sh, sl)
    H, L, C = df["High"].values, df["Low"].values, df["Close"].values
    up_px = H if BREAK_BY == "Wick" else C
    dn_px = L if BREAK_BY == "Wick" else C
    known_at = {}                       # a swing at bar i is only known at bar i + k
    for i, t in seq:
        known_at.setdefault(i + k, []).append((i, t))
    last_h = last_l = None
    state, since, flips = "none", None, 0
    broken_h = broken_l = None
    events = []                          # every trend change: bar, new state, broken swing, level
    for b in range(len(df)):
        for i, t in known_at.get(b, []):
            if t == "H": last_h = i
            else: last_l = i
        if last_h is not None and last_h != broken_h and up_px[b] > H[last_h]:
            broken_h = last_h
            if state != "up":
                state, since, flips = "up", b, flips + 1
                events.append(dict(bar=b, state="up", swing=last_h, level=float(H[last_h])))
        if last_l is not None and last_l != broken_l and dn_px[b] < L[last_l]:
            broken_l = last_l
            if state != "down":
                state, since, flips = "down", b, flips + 1
                events.append(dict(bar=b, state="down", swing=last_l, level=float(L[last_l])))
    labels = []                          # HH/HL/LH/LL tags for the last few swings
    prev = {"H": None, "L": None}
    for i, t in seq:
        p = prev[t]
        if p is not None:
            v, pv = (H[i], H[p]) if t == "H" else (L[i], L[p])
            labels.append((i, ("HH" if v > pv else "LH") if t == "H" else ("HL" if v > pv else "LL")))
        prev[t] = i
    return dict(state=state, since=since, flips=flips, seq=seq, labels=labels, events=events,
                protected_low=L[last_l] if last_l is not None else None)

def major_structure(df, k):
    """Major (swing) structure from the first candle.
    Uptrend: protected low = lowest low of the pullback before the last break of a major high.
             Trend turns DOWN only on a close below the protected low.
    Downtrend: mirror image. Internal swings inside a leg never flip the trend."""
    sh, sl = swings(df, k)
    H, L, C = df["High"].values, df["Low"].values, df["Close"].values
    up_px = H if BREAK_BY == "Wick" else C
    dn_px = L if BREAK_BY == "Wick" else C
    known_at = {}
    for i in sh: known_at.setdefault(i + k, []).append((i, "H"))
    for i in sl: known_at.setdefault(i + k, []).append((i, "L"))
    state, since, flips = "none", None, 0
    mh = ml = None            # armed major high / protected (major) low, as bar indexes
    cand_h = cand_l = None    # running extreme of the current leg
    events, majors, breaks = [], [], []
    def add_major(i, t):
        if i is not None and (i, t) not in majors:
            majors.append((i, t))
    for b in range(len(df)):
        for i, t in known_at.get(b, []):
            if state == "none":
                if t == "H": mh = i
                else: ml = i
            elif state == "up" and mh is None and t == "L" and cand_h is not None and i > cand_h:
                mh = cand_h; add_major(mh, "H")           # pullback confirmed -> leg high is now a major high
            elif state == "down" and ml is None and t == "H" and cand_l is not None and i > cand_l:
                ml = cand_l; add_major(ml, "L")
        # track the leg extreme only until it is confirmed by a pullback; after that it is frozen,
        # and only a CLOSE beyond it counts (wicks beyond a confirmed swing are ignored)
        if state == "up" and mh is None and (cand_h is None or H[b] > H[cand_h]): cand_h = b
        if state == "down" and ml is None and (cand_l is None or L[b] < L[cand_l]): cand_l = b
        # --- breaks ---
        if state in ("none", "down") and mh is not None and up_px[b] > H[mh]:
            seg = slice(mh, b + 1)
            ml = mh + int(np.argmin(L[seg])); add_major(ml, "L"); add_major(mh, "H")
            events.append(dict(bar=b, state="up", swing=mh, level=float(H[mh])))
            breaks.append(dict(bar=b, swing=mh, level=float(H[mh]), dir="up", kind="CHoCH" if state == "down" else "BOS"))
            state, since, flips = "up", b, flips + 1
            cand_h, mh = b, None
            continue
        if state in ("none", "up") and ml is not None and dn_px[b] < L[ml]:
            seg = slice(ml, b + 1)
            mh = ml + int(np.argmax(H[seg])); add_major(mh, "H"); add_major(ml, "L")
            events.append(dict(bar=b, state="down", swing=ml, level=float(L[ml])))
            breaks.append(dict(bar=b, swing=ml, level=float(L[ml]), dir="down", kind="CHoCH" if state == "up" else "BOS"))
            state, since, flips = "down", b, flips + 1
            cand_l, ml = b, None
            continue
        if state == "up" and mh is not None and up_px[b] > H[mh]:          # continuation BOS up
            breaks.append(dict(bar=b, swing=mh, level=float(H[mh]), dir="up", kind="BOS"))
            ml = mh + int(np.argmin(L[mh:b + 1])); add_major(ml, "L")
            cand_h, mh = b, None
        if state == "down" and ml is not None and dn_px[b] < L[ml]:        # continuation BOS down
            breaks.append(dict(bar=b, swing=ml, level=float(L[ml]), dir="down", kind="BOS"))
            mh = ml + int(np.argmax(H[ml:b + 1])); add_major(mh, "H")
            cand_l, ml = b, None
    majors.sort()
    pts = list(majors)                      # zigzag: majors + the current leg extreme, strictly alternating
    if state == "up" and cand_h is not None: pts.append((cand_h, "H"))
    if state == "down" and cand_l is not None: pts.append((cand_l, "L"))
    zig = []
    for i, t in sorted(set(pts)):
        if zig and zig[-1][1] == t:
            j = zig[-1][0]
            if (t == "H" and H[i] >= H[j]) or (t == "L" and L[i] <= L[j]):
                zig[-1] = (i, t)
        else:
            zig.append((i, t))
    labels, prev = [], {"H": None, "L": None}
    for i, t in majors:
        p = prev[t]
        if p is not None:
            v, pv = (H[i], H[p]) if t == "H" else (L[i], L[p])
            labels.append((i, ("HH" if v > pv else "LH") if t == "H" else ("HL" if v > pv else "LL")))
        prev[t] = i
    lo_i = ml if state == "up" else None
    hi_i = cand_h if state == "up" else None
    return dict(state=state, since=since, flips=flips, labels=labels, events=events,
                breaks=breaks, zigzag=zig, leg_extreme=(cand_h if state == "up" else cand_l),
                protected_bar=(ml if state == "up" else mh),
                protected=(float(L[ml]) if state == "up" and ml is not None else
                           float(H[mh]) if state == "down" and mh is not None else None),
                major_high=(float(H[mh]) if state == "up" and mh is not None else None),
                lo_i=lo_i, hi_i=hi_i, protected_low=(float(L[ml]) if ml is not None else None))

def get_structure(df, k):
    return major_structure(df, k) if TREND_METHOD == "Major swings" else structure_trend(df, k)

def trend_and_range(df, k):
    """Uptrend check (HH + HL) and the 0-50-100 range of the latest up-leg."""
    sh, sl = swings(df, k)
    if len(sh) < 2 or len(sl) < 2:
        return None
    H, L, C = df["High"].values, df["Low"].values, df["Close"].values
    hh = H[sh[-1]] > H[sh[-2]]
    hl = L[sl[-1]] > L[sl[-2]]
    intact = C[-1] > L[sl[-1]]
    st = get_structure(df, k) if TREND_METHOD != "Last two swings" else None
    if st is not None and st.get("lo_i") is not None and st.get("hi_i") is not None:
        iL, iH = st["lo_i"], st["hi_i"]
        iH = iL + int(np.argmax(H[iL:]))
    else:
        lows_before = [i for i in sl if i < sh[-1]]
        if not lows_before:
            return None
        iL = lows_before[-1]
        iH = iL + int(np.argmax(H[iL:]))
    lo, hi = L[iL], H[iH]
    if hi <= lo:
        return None
    up = (st["state"] == "up") if st else bool(hh and hl and intact)
    return dict(up=up, st=st, hh=bool(hh), hl=bool(hl), intact=bool(intact),
                lo=lo, hi=hi, mid=(lo + hi) / 2, iL=iL, iH=iH,
                pos=(C[-1] - lo) / (hi - lo) * 100)

def demand_zones(df, legout=1.5, max_base=3, strict=False):
    """Base (1..max_base small candles) + strong green leg-out candle (body >= legout x ATR).
    strict=True rejects zones whose base is longer than max_base (instead of trimming it)."""
    O, H, L, C = (df[c].values for c in ["Open", "High", "Low", "Close"])
    n_atr = atr_len(len(df))
    a = atr(df, n_atr).values
    zones = []
    for j in range(n_atr + 1, len(df)):
        # candidate leg-out: a green candle with some momentum; real strength is measured below
        if np.isnan(a[j-1]) or C[j] <= O[j] or C[j] - O[j] < 0.5 * a[j-1]:
            continue
        base = []
        s = j - 1
        is_base = lambda q: (H[q] - L[q] > 0) and not (abs(C[q] - O[q]) > 0.5 * (H[q] - L[q]) and (H[q] - L[q]) > 0.8 * a[j-1])
        while s >= 1 and len(base) < max_base:
            if not is_base(s):
                break
            base.append(s)
            s -= 1
        if not base:
            continue
        if strict and s >= 1 and len(base) == max_base and is_base(s):
            continue                    # base longer than allowed
        prox = max(max(O[i], C[i]) for i in base)
        dist = min(L[i] for i in base)
        if C[j] <= max(H[i] for i in base) or prox <= dist:
            continue
        # leg-out strength = move from zone top to the close of the leg-out (gap-ups count),
        # continuing through strong green candles that follow (up to 5 candles)
        k = j
        while k + 1 < len(df) and k - j < 4 and C[k+1] > O[k+1] and (C[k+1] - O[k+1]) >= 0.5 * (H[k+1] - L[k+1]):
            k += 1
        strength = (C[k] - prox) / a[j-1]
        if strength < legout:
            continue
        # after the leg-out: tested? broken?
        after_low = L[k+1:-1]          # after the leg-out; exclude today, so a touch today still counts as fresh
        after_close = C[k+1:]
        broken = len(after_close) and after_close.min() < dist
        tested = len(after_low) and after_low.min() <= prox
        zones.append(dict(start=min(base), legout=j, prox=prox, dist=dist,
                          tested=bool(tested), broken=bool(broken), bases=len(base),
                          strength=round(float(strength), 2), gap=bool(O[j] > max(H[i] for i in base)),
                          legout_candles=k - j + 1, legout_end=k, atr=float(a[j-1]),
                          height_atr=float((prox - dist) / a[j-1]),
                          move_vs_zone=float((C[k] - prox) / (prox - dist)),
                          base_hi=float(max(H[i] for i in base))))
    return zones

def higher_tf_up(df_hi, tf):
    t = trend_and_range(df_hi, swing_bars(tf))
    return bool(t and t["up"])

GRADE_MIN = {"A+": 8.0, "A": 6.5, "B": 5.0, "All": -1}

def grade_of(score):
    return "A+" if score >= 8 else "A" if score >= 6.5 else "B" if score >= 5 else "C"

def zone_score(z, tr):
    """Quality score 0-10 from the classic demand-zone strength factors."""
    entry, stop = z["prox"], z["dist"] * 0.995
    risk = max(entry - stop, 1e-9)
    room_r = (tr["hi"] - entry) / risk if tr else 0
    depth = (z["prox"] - tr["lo"]) / (tr["hi"] - tr["lo"]) * 100 if tr and tr["hi"] > tr["lo"] else 50
    parts = {
        "Leg-out strength":   min(z["strength"] / 3.0, 1) * 2.5,                       # >= 3x ATR = full
        "Leg-out vs zone":    min(z.get("move_vs_zone", 0) / 4.0, 1) * 2.0,             # >= 4x zone height = full
        "Few base candles":   {1: 1.5, 2: 1.2, 3: 0.8}.get(z["bases"], 0.3),
        "Tight base":         1.0 if z.get("height_atr", 9) <= 0.5 else 0.6 if z.get("height_atr", 9) <= 1.0 else 0.2,
        "Gap-up leg-out":     0.5 if z.get("gap") else 0.0,
        "Fresh":              0.0 if z["tested"] else 1.0,
        "Room to target":     1.0 if room_r >= 3 else 0.6 if room_r >= 2 else 0.0,
        "Deep discount":      0.5 if depth <= 25 else 0.25 if depth <= 50 else 0.0,
    }
    score = round(sum(parts.values()), 1)
    return score, grade_of(score), parts

def analyse(sym, df, tf):
    df = df.dropna()
    k = swing_bars(tf)
    if len(df) < max(4 * k + 6, 12):
        return None
    tr = trend_and_range(df, k)
    if tr is None or not tr["up"]:
        return None
    internal = structure_trend(df, k)["state"]
    if REQUIRE_INTERNAL_UP and internal != "up":
        return None
    close = df["Close"].iloc[-1]
    if close >= tr["mid"]:
        return None                       # not in discount
    best, others = None, []
    for z in demand_zones(df, LEGOUT_ATR, MAX_BASE):
        if z["broken"] or (FRESH_ONLY and z["tested"]) or z["dist"] > close:
            continue
        if z["prox"] > tr["mid"]:
            continue                      # zone itself must be in discount
        score, grade, parts = zone_score(z, tr)
        zz = dict(z, score=score, grade=grade, parts=parts)
        others.append(zz)
        if score < GRADE_MIN[MIN_ZONE_GRADE]:
            continue
        dist_pct = (close - z["prox"]) / z["prox"] * 100
        inside = z["dist"] <= close <= z["prox"]
        ok = (0 <= dist_pct <= DISTANCE_PCT) or (INCLUDE_INSIDE and inside)
        if ok and (best is None or (score, z["prox"]) > (best["score"], best["prox"])):   # best quality, then nearest
            best = dict(zz, dist_pct=dist_pct, inside=inside)
    if best is None:
        return None
    others = [o for o in others if o["legout"] != best["legout"]]
    entry, stop = best["prox"], best["dist"] * 0.995
    risk = entry - stop
    return {
        "Symbol": sym, "Timeframe": tf, "Grade": best["grade"], "Zone score": best["score"], "Close": round(close, 2),
        "Zone top": round(best["prox"], 2), "Zone bottom": round(best["dist"], 2),
        "Distance %": 0.0 if best["inside"] else round(best["dist_pct"], 2),
        "Status": "INSIDE zone" if best["inside"] else "Approaching",
        "Zone date": df.index[best["legout"]].date(),
        "Trend since": (df.index[tr["st"]["since"]].date() if tr.get("st") and tr["st"]["since"] is not None else "-"),
        "Internal trend": internal.upper(),
        "Protected low": (round(tr["st"]["protected"], 2) if tr.get("st") and tr["st"].get("protected") is not None else "-"),
        "Last swings": (" ".join(lb for _, lb in tr["st"]["labels"][-4:]) if tr.get("st") else "-"),
        "Swing low (0)": round(tr["lo"], 2), "Swing high (100)": round(tr["hi"], 2),
        "50% level": round(tr["mid"], 2), "Position in range %": round(tr["pos"], 1),
        "Stop": round(stop, 2), "1:2 target": round(entry + 2 * risk, 2),
        "1:3 target": round(entry + 3 * risk, 2),
        "1:2 below swing high?": "Yes" if entry + 2 * risk <= tr["hi"] else "No",
        "Strengths": ", ".join(k_ for k_, v in best["parts"].items() if v > 0),
        "_zone": best, "_tr": tr, "_others": others,
    }
SHORT = {"Daily": "D", "Weekly": "W", "Monthly": "M", "Quarterly": "Q", "Half-yearly": "H", "Yearly": "Y",
         "60 min": "60m", "75 min": "75m", "125 min": "125m", "240 min": "240m"}
WIT_EXEC = [tf for tf, on in [("Daily", WIT_EXEC_DAILY), ("240 min", WIT_EXEC_240MIN), ("125 min", WIT_EXEC_125MIN),
            ("75 min", WIT_EXEC_75MIN), ("60 min", WIT_EXEC_60MIN)] if on]
INCOME_TRADES = {                    # trade: (location timeframe, execution timeframes)
    "YIT":  ("Yearly",      ["Half-yearly", "Quarterly"]),
    "HYIT": ("Half-yearly", ["Quarterly", "Monthly"]),
    "QIT":  ("Quarterly",   ["Monthly", "Weekly"]),
    "MIT":  ("Monthly",     ["Weekly", "Daily"]),
    "WIT":  ("Weekly",      WIT_EXEC),
}
TRADES = list(INCOME_TRADES) if TRADE_TYPE == "All" else [TRADE_TYPE]

def execution_zones_strict(df):
    """Best-quality execution zones: 1..EXEC_MAX_BASE boring candles (strict), tight base,
    explosive leg-out of 1 or more strong green candles. Returns zones with an execution score."""
    O, H, L, C = (df[c].values for c in ["Open", "High", "Low", "Close"])
    n = len(df)
    n_atr = atr_len(n)
    a = atr(df, n_atr).values
    rng_ = H - L
    body = np.abs(C - O)
    boring = (rng_ > 0) & (body <= EXEC_BASE_BODY_PCT / 100 * rng_)
    decisive_green = (C > O) & (body >= 0.5 * np.where(rng_ > 0, rng_, np.inf))
    zones = []
    for j in range(n_atr + 1, n):
        A = a[j - 1]
        if np.isnan(A) or A <= 0 or not decisive_green[j] or body[j] < EXEC_FIRST_CANDLE_ATR * A:
            continue
        base, s_ = [], j - 1
        while s_ >= 0 and boring[s_] and len(base) < EXEC_MAX_BASE:
            base.append(s_); s_ -= 1
        if not base:
            continue
        if s_ >= 0 and boring[s_]:
            continue                                  # more than EXEC_MAX_BASE base candles: rejected
        b_hi = max(H[i] for i in base); b_lo = min(L[i] for i in base)
        if b_hi - b_lo > EXEC_BASE_MAX_ATR * A or C[j] <= b_hi:
            continue
        prox = max(max(O[i], C[i]) for i in base); dist = b_lo
        height = prox - dist
        if height <= 0:
            continue
        k = j
        while k + 1 < n and k - j < 4 and decisive_green[k + 1]:
            k += 1                                    # leg-out continues while strong green candles follow
        move = C[k] - prox
        total_atr = move / A
        vs_zone = move / height
        if total_atr < EXEC_LEGOUT_TOTAL_ATR or vs_zone < EXEC_LEGOUT_VS_ZONE:
            continue
        gap = bool(O[j] > b_hi)
        after_low, after_close = L[k + 1:-1], C[k + 1:]
        tested = bool(len(after_low) and after_low.min() <= prox)
        broken = bool(len(after_close) and after_close.min() < dist)
        score = total_atr + 0.5 * min(vs_zone, 8) + (1.0 if gap else 0) - 0.5 * (len(base) - 1)
        zones.append(dict(start=min(base), legout=j, legout_end=k, prox=prox, dist=dist,
                          bases=len(base), legout_candles=k - j + 1, strength=round(float(body[j] / A), 2),
                          total_atr=round(float(total_atr), 2), vs_zone=round(float(vs_zone), 1),
                          gap=gap, tested=tested, broken=broken, score=round(float(score), 1)))
    return zones

def location_zones(df):
    return [z for z in demand_zones(df, LOCATION_LEGOUT_ATR, LOCATION_MAX_BASE, strict=True)
            if not z["broken"] and not (LOCATION_FRESH_ONLY and z["tested"])]

def execution_zones(df):
    return [z for z in execution_zones_strict(df)
            if not z["broken"] and not (EXEC_FRESH_ONLY and z["tested"])]

def coincide(loc, ex):
    if EXEC_INSIDE_LOCATION:
        return ex["dist"] >= loc["dist"] and ex["prox"] <= loc["prox"]
    return max(loc["dist"], ex["dist"]) <= min(loc["prox"], ex["prox"])

def income_trades(sym, dfs):
    """For each selected trade type: location zone on the big timeframe + coinciding execution zone."""
    close = None
    for tf in TF_ORDER:
        if tf in dfs and len(dfs[tf]):
            close = float(dfs[tf]["Close"].iloc[-1]); break
    if close is None:
        return []
    out = []
    for trade in TRADES:
        loc_tf, exec_tfs = INCOME_TRADES[trade]
        if loc_tf not in dfs or len(dfs[loc_tf]) < 6:
            continue
        locs = [z for z in location_zones(dfs[loc_tf]) if z["dist"] <= close]
        if not locs:
            continue
        best = None
        for etf in exec_tfs:
            if etf not in dfs or len(dfs[etf]) < 12:
                continue
            for ex in execution_zones(dfs[etf]):
                if ex["dist"] > close:
                    continue
                inside = ex["dist"] <= close <= ex["prox"]
                dist_pct = (close - ex["prox"]) / ex["prox"] * 100
                if NEAR_ONLY and not (inside or 0 <= dist_pct <= DISTANCE_PCT):
                    continue
                for loc in locs:
                    if not coincide(loc, ex):
                        continue
                    cand = dict(loc=loc, ex=ex, etf=etf, inside=inside, dist_pct=max(dist_pct, 0.0))
                    key = (ex["score"], ex["prox"])                         # best execution first, then nearest
                    if best is None or key > (best["ex"]["score"], best["ex"]["prox"]):
                        best = cand
        if best is None:
            continue
        loc, ex, etf = best["loc"], best["ex"], best["etf"]
        entry, stop = ex["prox"], ex["dist"] * 0.995
        risk = entry - stop
        out.append({
            "Trade": trade, "Symbol": sym, "Close": round(close, 2),
            "Location": f'{SHORT[loc_tf]} {loc["dist"]:.1f}-{loc["prox"]:.1f} ({dfs[loc_tf].index[loc["legout"]]:%b %Y}, {loc["bases"]} base)',
            "Execution": f'{SHORT[etf]} {ex["dist"]:.1f}-{ex["prox"]:.1f} ({dfs[etf].index[ex["legout"]]:{DATE_FMT[etf]}})',
            "Exec score": ex["score"],
            "Base candles": ex["bases"],
            "Leg-out": f'{ex["legout_candles"]} candle(s), {ex["total_atr"]}x ATR, {ex["vs_zone"]}x zone' + (", gap-up" if ex["gap"] else ""),
            "Entry": round(entry, 2), "Stop": round(stop, 2),
            "Distance %": 0.0 if best["inside"] else round(best["dist_pct"], 2),
            "Status": "INSIDE zone" if best["inside"] else "Approaching",
            "1:2 target": round(entry + 2 * risk, 2), "1:3 target": round(entry + 3 * risk, 2),
            "_loc": loc, "_ex": ex, "_loc_tf": loc_tf, "_etf": etf,
        })
    return out


# ---------------- Breakouts and new zones forming ----------------
AUTO_LOOKBACK = {"60 min": 50, "75 min": 50, "125 min": 50, "240 min": 50, "Daily": 50, "Weekly": 26,
                 "Monthly": 12, "Quarterly": 8, "Half-yearly": 6, "Yearly": 5}

def _plan(top, bottom):
    stop = bottom * 0.995
    risk = top - stop
    return stop, top + 2 * risk, top + 3 * risk

def breakout_scan(sym, df, tf):
    """Latest candle(s) closing strongly above the highest high of the last N candles."""
    n = len(df)
    look = BREAKOUT_LOOKBACK if BREAKOUT_LOOKBACK > 0 else AUTO_LOOKBACK[tf]
    if n < look + 15:
        return None
    k = swing_bars(tf)
    a = atr(df, atr_len(n)).values
    O, H, L, C = (df[c].values for c in ["Open", "High", "Low", "Close"])
    V = df["Volume"].values.astype(float) if "Volume" in df.columns else None
    found = None
    for j in range(max(n - BREAKOUT_RECENT, look + 1), n):
        A = a[j - 1]
        if np.isnan(A) or A <= 0:
            continue
        seg = H[j - look:j]
        level = float(seg.max()); lvl_i = j - look + int(np.argmax(seg))
        rng_ = H[j] - L[j]
        if C[j] <= level or C[j] <= O[j] or (C[j] - O[j]) < BREAKOUT_BODY_ATR * A:
            continue
        if rng_ <= 0 or (C[j] - L[j]) / rng_ < 0.6:          # must close in the top 40% of the candle
            continue
        if C[-1] <= level or (C[-1] - level) / level * 100 > MAX_EXTENSION_PCT:
            continue                                         # failed back below, or already too far above
        vol_x = None
        if V is not None and j >= 20:
            avg = np.nanmean(V[j - 20:j])
            vol_x = float(V[j] / avg) if avg and avg > 0 and not np.isnan(V[j]) else None
        if BREAKOUT_VOL_X > 0 and vol_x is not None and vol_x < BREAKOUT_VOL_X:
            continue
        found = (j, level, lvl_i, vol_x, float((C[j] - O[j]) / A))
    if found is None:
        return None
    j, level, lvl_i, vol_x, body_atr = found
    before = get_structure(df.iloc[:j], k)["state"] if j > 20 else "none"
    after = get_structure(df, k)["state"]
    kind = ("Trend change (down → up)" if before == "down" and after == "up"
            else "Trend continuation" if before == "up" else "Range breakout")
    touches = int(np.sum(np.abs(H[j - look:j] - level) / level <= 0.02))
    # the base just before the breakout = the new demand zone it created (for a retest entry)
    tr = trend_and_range(df, k)
    zone = None
    for z in demand_zones(df, 0.5, MAX_BASE):
        if z["legout"] <= j <= z.get("legout_end", z["legout"]) and not z["broken"]:
            zone = z
    close = float(C[-1])
    r = {"Symbol": sym, "Timeframe": tf, "Setup": "Breakout", "Breakout type": kind,
         "Close": round(close, 2), "Breakout level": round(level, 2),
         "Above level %": round((close - level) / level * 100, 2),
         "Breakout candle": df.index[j].date(), "Body x ATR": round(body_atr, 2),
         "Volume x avg": round(vol_x, 2) if vol_x is not None else "-",
         "Level set": df.index[lvl_i].date(), "Level touches": touches,
         "Trend now": after.upper(),
         "_kind": "breakout", "_j": j, "_level": level, "_lvl_i": lvl_i, "_tr": tr}
    if zone is not None:
        stop, t2, t3 = _plan(zone["prox"], zone["dist"])
        sc, gr, parts = zone_score(zone, tr) if tr else (0, "-", {})
        r.update({"New zone": f'{zone["dist"]:.1f}-{zone["prox"]:.1f}', "Zone grade": gr,
                  "Retest entry": round(zone["prox"], 2), "Stop": round(stop, 2),
                  "1:2 target": round(t2, 2), "1:3 target": round(t3, 2),
                  "Distance %": round((close - zone["prox"]) / zone["prox"] * 100, 2),
                  "_zone": dict(zone, score=sc, grade=gr, parts=parts)})
    return r

def forming_scan(sym, df, tf):
    """A zone whose leg-out just finished, or a 1-3 candle base sitting right now (zone may be born next candle)."""
    n = len(df)
    k = swing_bars(tf)
    if n < max(4 * k + 6, 20):
        return None
    st = get_structure(df, k)
    if FORMING_REQUIRE_UPTREND and st["state"] != "up":
        return None
    tr = trend_and_range(df, k)
    O, H, L, C = (df[c].values for c in ["Open", "High", "Low", "Close"])
    a = atr(df, atr_len(n)).values
    close = float(C[-1])
    base_info = {"Symbol": sym, "Timeframe": tf, "Trend now": st["state"].upper(), "Close": round(close, 2), "_tr": tr}
    # A) zone just formed: leg-out ended in the last FORMING_RECENT candles
    best = None
    for z in demand_zones(df, LEGOUT_ATR, MAX_BASE):
        if z["broken"] or z.get("legout_end", z["legout"]) < n - FORMING_RECENT:
            continue
        sc, gr, parts = zone_score(z, tr) if tr else (0, "C", {})
        if sc < GRADE_MIN[MIN_ZONE_GRADE]:
            continue
        if best is None or sc > best["score"]:
            best = dict(z, score=sc, grade=gr, parts=parts)
    if best is not None:
        stop, t2, t3 = _plan(best["prox"], best["dist"])
        return dict(base_info, **{
            "Setup": "New zone just formed", "Zone": f'{best["dist"]:.1f}-{best["prox"]:.1f}',
            "Zone grade": best["grade"], "Zone score": best["score"],
            "Leg-out": f'{best["legout_candles"]} candle(s), {best["strength"]}x ATR' + (", gap-up" if best.get("gap") else ""),
            "Retest entry": round(best["prox"], 2), "Stop": round(stop, 2),
            "1:2 target": round(t2, 2), "1:3 target": round(t3, 2),
            "Distance %": round((close - best["prox"]) / best["prox"] * 100, 2),
            "Trigger (close above)": "-", "_kind": "forming", "_zone": best})
    # B) base forming right now: the last 1-3 candles are tight boring candles after a real move
    if not FORMING_SHOW_BASES:
        return None
    rng_ = H - L; body = np.abs(C - O)
    boring = lambda q: rng_[q] > 0 and body[q] <= 0.5 * rng_[q]
    base, q = [], n - 1
    while q >= 1 and len(base) < 3 and boring(q):
        base.append(q); q -= 1
    if not base or boring(q):
        return None
    A = a[min(base) - 1]
    if np.isnan(A) or A <= 0:
        return None
    b_hi = float(max(H[i] for i in base)); b_lo = float(min(L[i] for i in base))
    top = float(max(max(O[i], C[i]) for i in base))
    if b_hi - b_lo > 1.2 * A or top <= b_lo:
        return None
    if tr and top > tr["mid"]:
        return None                                          # potential zone must sit in discount
    trigger = max(b_hi, top + LEGOUT_ATR * A)
    stop, t2, t3 = _plan(top, b_lo)
    z = dict(start=min(base), legout=n - 1, legout_end=n - 1, prox=top, dist=b_lo, bases=len(base),
             strength=0.0, tested=False, broken=False, gap=False, legout_candles=0, potential=True)
    return dict(base_info, **{
        "Setup": "Base forming (zone not born yet)", "Zone": f"{b_lo:.1f}-{top:.1f}",
        "Zone grade": "-", "Zone score": "-", "Leg-out": "waiting",
        "Retest entry": round(top, 2), "Stop": round(stop, 2),
        "1:2 target": round(t2, 2), "1:3 target": round(t3, 2), "Distance %": round((close - top) / top * 100, 2),
        "Trigger (close above)": round(trigger, 2), "_kind": "forming", "_zone": z})


# ---------------- Ready to break out (consolidation under resistance) ----------------
CONSOL_WINDOWS = {"60 min": [60, 45, 30, 20], "75 min": [60, 45, 30, 20], "125 min": [45, 30, 20],
                  "240 min": [45, 30, 20], "Daily": [60, 45, 30, 20], "Weekly": [24, 16, 12, 8],
                  "Monthly": [12, 9, 6], "Quarterly": [8, 6, 4], "Half-yearly": [6, 4], "Yearly": [5, 4]}
AUTO_RANGE_PCT = {"60 min": 6, "75 min": 6, "125 min": 8, "240 min": 10, "Daily": 15, "Weekly": 25,
                  "Monthly": 35, "Quarterly": 45, "Half-yearly": 55, "Yearly": 70}

def _count_touches(H, hi, tol=0.015):
    """Separate visits to the top of the range (consecutive candles count once)."""
    near = H >= hi * (1 - tol)
    return int(np.sum(near[1:] & ~near[:-1]) + (1 if near[0] else 0))

def prebreakout_scan(sym, df, tf):
    n = len(df)
    O, H, L, C = (df[c].values for c in ["Open", "High", "Low", "Close"])
    V = df["Volume"].values.astype(float) if "Volume" in df.columns else None
    close = float(C[-1])
    max_w = CONSOL_MAX_RANGE_PCT if CONSOL_MAX_RANGE_PCT > 0 else AUTO_RANGE_PCT[tf]
    found = None
    for w in CONSOL_WINDOWS[tf]:                      # longest window that is still a tight range
        if n < w + 10:
            continue
        hi, lo = float(H[n - w:].max()), float(L[n - w:].min())
        width = (hi - lo) / lo * 100
        if width <= max_w:
            found = (w, hi, lo, width)
            break
    if found is None:
        return None
    w, hi, lo, width = found
    below = (hi - close) / hi * 100
    if below > NEAR_TOP_PCT or close > hi:
        return None
    pre = L[max(0, n - 3 * w): n - w]
    prior_run = (hi - pre.min()) / pre.min() * 100 if len(pre) else 0.0
    if REQUIRE_PRIOR_UPTREND and prior_run < PRIOR_RUN_PCT:
        return None
    t = max(w // 3, 2)
    s1, s2, s3 = slice(n - w, n - w + t), slice(n - w + t, n - t), slice(n - t, n)
    r1 = H[s1].max() - L[s1].min(); r3 = H[s3].max() - L[s3].min()
    contraction = r3 / r1 if r1 > 0 else 1.0
    l1, l2, l3 = L[s1].min(), (L[s2].min() if n - t > n - w + t else L[s1].min()), L[s3].min()
    hl_strict, hl_loose = (l3 > l2 > l1), (l3 > l1)
    touches = _count_touches(H[n - w:], hi)
    vol_ratio = None
    if V is not None and np.nanmean(V[n - w:]) > 0:
        vol_ratio = float(np.nanmean(V[s3]) / np.nanmean(V[n - w:]))
    parts = {
        "Tight range":        max(0.0, 1 - width / max_w) * 2.0,
        "Long consolidation": min(w / max(CONSOL_WINDOWS[tf]), 1) * 1.0,
        "Range contracting":  1.5 if contraction <= 0.5 else 1.0 if contraction <= 0.75 else 0.4 if contraction <= 1 else 0.0,
        "Close to breakout":  1.5 if below <= 2 else 1.0 if below <= 4 else 0.5,
        "Higher lows":        1.5 if hl_strict else 0.8 if hl_loose else 0.0,
        "Resistance tested":  1.0 if touches >= 3 else 0.6 if touches == 2 else 0.0,
        "Volume drying up":   (1.0 if vol_ratio <= 0.8 else 0.5 if vol_ratio <= 1.0 else 0.0) if vol_ratio is not None else 0.5,
        "Prior uptrend":      0.5 if prior_run >= 30 else 0.25 if prior_run >= 15 else 0.0,
    }
    score = round(sum(parts.values()), 1)
    if score < MIN_READINESS:
        return None
    trigger = hi * 1.002
    stop_base = l3 if STOP_BELOW == "Last higher low" else lo
    stop = stop_base * 0.995
    risk = trigger - stop
    if risk <= 0:
        return None
    k = swing_bars(tf)
    st = get_structure(df, k)
    return {
        "Symbol": sym, "Timeframe": tf, "Setup": "Ready to break out", "Readiness": score,
        "Grade": grade_of(score), "Close": round(close, 2),
        "Breakout trigger": round(trigger, 2), "Below trigger %": round(below, 2),
        "Base": f"{w} candles, {lo:.1f}-{hi:.1f}", "Range width %": round(width, 1),
        "Contraction": f"{contraction:.2f}x", "Higher lows": "Yes" if hl_strict else ("Partly" if hl_loose else "No"),
        "Resistance touches": touches,
        "Volume (recent vs base)": round(vol_ratio, 2) if vol_ratio is not None else "-",
        "Prior run %": round(prior_run, 1), "Trend now": st["state"].upper(),
        "Stop": round(stop, 2), "Risk %": round(risk / trigger * 100, 2),
        "1:2 target": round(trigger + 2 * risk, 2), "1:3 target": round(trigger + 3 * risk, 2),
        "Measured move": round(hi + (hi - lo), 2),
        "_kind": "prebreakout", "_w": w, "_hi": hi, "_lo": lo, "_l3": float(l3), "_parts": parts,
    }

if SCAN_MODE == "Income trades" and "WIT" in TRADES and not WIT_EXEC:
    raise SystemExit("Tick at least one WIT execution timeframe.")
if SCAN_MODE == "Trend + zone" and HIGHER_TF_TREND != "None" and TF_ORDER.index(HIGHER_TF_TREND) <= TF_ORDER.index(TIMEFRAME):
    raise SystemExit("HIGHER_TF_TREND must be a higher timeframe than TIMEFRAME (or None).")
print("Mode:", SCAN_MODE, "|", ("trades: " + ", ".join(TRADES)) if SCAN_MODE == "Income trades" else TIMEFRAME)
print("Scanner logic ready:", TIMEFRAME, "| swing bars:", swing_bars(TIMEFRAME),
      "| trend:", TREND_METHOD, "by", BREAK_BY,
      "| higher-TF trend:", HIGHER_TF_TREND)