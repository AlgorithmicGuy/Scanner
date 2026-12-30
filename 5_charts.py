#@title 7. Charts
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import os
SIZES = {"Normal": ((11, 6), 1.0), "Large": ((15, 8.5), 1.25), "Extra large": ((20, 11.5), 1.55)}
FIGSIZE, FS = SIZES[CHART_SIZE]
plt.rcParams.update({"figure.dpi": 110, "font.size": 9 * FS, "axes.titlesize": 10.5 * FS,
                     "xtick.labelsize": 8.5 * FS, "ytick.labelsize": 8.5 * FS})
AUTO_CANDLES = {"60 min": 120, "75 min": 120, "125 min": 120, "240 min": 120, "Daily": 120, "Weekly": 100,
                "Monthly": 72, "Quarterly": 48, "Half-yearly": 30, "Yearly": 20}
if SAVE_CHART_IMAGES:
    os.makedirs("charts", exist_ok=True)

def visible(tf):
    return CHART_CANDLES if CHART_CANDLES > 0 else AUTO_CANDLES[tf]

def draw_candles(ax, df):
    x = np.arange(len(df))
    col = np.where(df["Close"] >= df["Open"], "#16a34a", "#dc2626")
    w = 0.72
    ax.vlines(x, df["Low"], df["High"], color=col, lw=1.1 * FS, zorder=3)
    ax.bar(x, (df["Close"] - df["Open"]).abs().clip(lower=(df["High"] - df["Low"]).mean() * 0.01),
           bottom=df[["Open", "Close"]].min(axis=1), color=col, width=w, zorder=3)
    return x

def price_tag(ax, y, text, color, xpos):
    """Collected and drawn in finish(), where tags that sit too close are spread apart."""
    if not hasattr(ax, "_tags"):
        ax._tags = []
    ax._tags.append((y, text, color, xpos))

def draw_tags(ax):
    tags = sorted(getattr(ax, "_tags", []), key=lambda t: t[0])
    if not tags:
        return
    y0, y1 = ax.get_ylim()
    gap = (y1 - y0) * 0.045
    placed = []
    for y, text, color, xpos in tags:
        yy = y if not placed or y - placed[-1] >= gap else placed[-1] + gap
        placed.append(yy)
        ax.text(xpos, yy, f" {text} ", color="white", fontsize=8 * FS, fontweight="bold", va="center", ha="left",
                bbox=dict(boxstyle="round,pad=0.25", fc=color, ec="none"), zorder=6, clip_on=False)

def zone_box(ax, x0, x1, lo, hi, color, label, alpha=0.22, n=None, below=False):
    ax.add_patch(Rectangle((x0, lo), x1 - x0, hi - lo, facecolor=color, alpha=alpha, edgecolor=color, lw=1.4, zorder=2))
    # label sits inside the chart: from the zone start if there is room, otherwise right-aligned at the end
    room = n is None or x0 < n * 0.6
    ax.text(x0 + 0.5 if room else n - 1, lo if below else hi, f" {label} ", color=color, fontsize=8.5 * FS,
            fontweight="bold", va="top" if below else "bottom", ha="left" if room else "right", zorder=6,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))

def finish(ax, fig, df, tf, title, levels, fname):
    n = len(df)
    lo = min([df["Low"].min()] + [v for v in levels if v is not None])
    hi = max([df["High"].max()] + [v for v in levels if v is not None])
    pad = (hi - lo) * 0.05
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n + max(3, n * 0.02))
    ax.grid(alpha=0.18)
    step = max(n // 8, 1)
    x = np.arange(n)
    ax.set_xticks(x[::step]); ax.set_xticklabels([d.strftime(DATE_FMT[tf]) for d in df.index[::step]])
    ax.yaxis.tick_right()
    ax.set_title(title, loc="left")
    draw_tags(ax)
    fig.tight_layout()
    if SAVE_CHART_IMAGES:
        fig.savefig(os.path.join("charts", fname), dpi=200)
    plt.show()

MAX_WHOLE_BARS = {"60 min": 600, "75 min": 400, "125 min": 300, "240 min": 600, "Daily": 1500, "Weekly": 800, "Monthly": 400, "Quarterly": 200, "Half-yearly": 120, "Yearly": 60}

def window_start(n, tf, earliest=None):
    if CHART_RANGE == "Whole history":
        return max(0, n - MAX_WHOLE_BARS[tf])
    v = visible(tf)
    start = n - v
    if earliest is not None:
        start = min(start, earliest)
    return max(0, start, n - int(v * 1.6))        # never squeeze in more than ~1.6x the chosen candles

def last_changes(full, tf):
    st = get_structure(full, swing_bars(tf))
    ev = st["events"][-SHOW_LAST_CHANGES:] if (MARK_TREND_CHANGES and SHOW_LAST_CHANGES > 0) else []
    return st, ev

def earliest_needed(full, tf, other=None):
    _, ev = last_changes(full, tf)
    cands = [e["swing"] - 5 for e in ev] + ([other] if other is not None else [])
    return min(cands) if cands else None

def draw_trend_changes(ax, full, tf, off):
    """Reference-style structure: zigzag, thin line at each broken level, last trend-change labels,
    protected low/high and current leg extreme, plus a Swing / Internal status box."""
    st, ev = last_changes(full, tf)
    n = len(full)
    H, L = full["High"].values, full["Low"].values
    px = lambda i, t: H[i] if t == "H" else L[i]
    if DRAW_ZIGZAG and st.get("zigzag"):
        zz = st["zigzag"]
        keep = [k for k, (i, t) in enumerate(zz) if i >= off]
        if keep:
            k0 = max(keep[0] - 1, 0)
            seg = zz[k0:]
            ax.plot([max(i - off, -0.5) for i, _ in seg], [px(i, t) for i, t in seg], color="#9ca3af", lw=1.1 * FS, zorder=1)
    if DRAW_BREAK_LINES:
        for b in st.get("breaks", []):
            if b["bar"] < off:
                continue
            ax.hlines(b["level"], max(b["swing"] - off, 0), b["bar"] - off, colors="#111827", lw=0.8, zorder=2)
    for e in ev:
        if e["bar"] < off:
            continue
        x0, x1 = max(e["swing"] - off, 0), e["bar"] - off
        up = e["state"] == "up"
        colr = "#16a34a" if up else "#dc2626"
        ax.hlines(e["level"], x0, x1, colors=colr, lw=1.8 * FS, zorder=4)
        ax.annotate(("▲ UP" if up else "▼ DOWN") + "\n" + full.index[e["bar"]].strftime(DATE_FMT[tf]),
                    (x1, e["level"]), textcoords="offset points", xytext=(4, 8 if up else -22),
                    fontsize=8 * FS, color=colr, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=colr, lw=0.8, alpha=0.9), zorder=7)
    if not MARK_TREND_CHANGES:
        return
    if TREND_METHOD == "Major swings" and SHOW_PROTECTED:
        if st.get("protected") is not None and st.get("protected_bar") is not None and st["protected_bar"] >= off:
            pc = "#16a34a" if st["state"] == "up" else "#dc2626"
            ax.scatter([st["protected_bar"] - off], [st["protected"]], s=90, facecolors="none", edgecolors="#9ca3af", lw=1.5, zorder=4)
            ax.text(st["protected_bar"] - off, st["protected"],
                    ("\nprotected low " if st["state"] == "up" else "protected high\n") + f'{st["protected"]:.1f}',
                    color=pc, fontsize=7.5, ha="center", va="top" if st["state"] == "up" else "bottom")
        le = st.get("leg_extreme")
        if le is not None and le >= off:
            t = "H" if st["state"] == "up" else "L"
            ax.scatter([le - off], [px(le, t)], s=90, facecolors="none", edgecolors="#9ca3af", lw=1.5, zorder=4)
            ax.hlines(px(le, t), le - off, n - off - 1, colors="#6b7280", lw=0.8, zorder=2)
    if not SHOW_STATUS_BOX:
        return
    internal = structure_trend(full, swing_bars(tf))["state"]
    word = {"up": "UP", "down": "DOWN", "none": "-"}
    col = lambda s_: "#166534" if s_ == "up" else "#991b1b" if s_ == "down" else "#374151"
    rows = [(f"{SHORT[tf]} (Swing)", st["state"]), ("Internal", internal)]
    for j, (lab, s_) in enumerate(rows):
        y = 0.97 - j * 0.065
        ax.text(0.985, y, f" {lab}: {word[s_]} ", transform=ax.transAxes, ha="right", va="top", fontsize=8.5,
                color="white", fontweight="bold", bbox=dict(boxstyle="square,pad=0.3", fc=col(s_), ec="none"))

def chart(r):
    full = r["_df"]
    tf = r["Timeframe"]
    off = window_start(len(full), tf, earliest_needed(full, tf, r["_zone"]["start"] - 3))
    df = full.iloc[off:]
    z, tr = r["_zone"], r["_tr"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    x = draw_candles(ax, df)
    n = len(df)
    GC = {"A+": "#15803d", "A": "#16a34a", "B": "#ca8a04", "C": "#9ca3af"}
    if SHOW_OTHER_ZONES:
        for o in sorted(r.get("_others", []), key=lambda o: -o["prox"])[:3]:
            if o["prox"] < df["Low"].min() * 0.9:
                continue
            ax.add_patch(Rectangle((max(o["start"] - off, 0) - 0.5, o["dist"]), n + 2 - max(o["start"] - off, 0),
                                   o["prox"] - o["dist"], facecolor=GC[o["grade"]], alpha=0.08,
                                   edgecolor=GC[o["grade"]], lw=0.8, ls="--", zorder=1))
            ax.text(n - 1, o["dist"], f' {o["grade"]} ({o["score"]}) {o["dist"]:.1f}-{o["prox"]:.1f} ', color=GC[o["grade"]],
                    fontsize=7.5 * FS, ha="right", va="top", zorder=5)
    zone_box(ax, max(z["start"] - off, 0) - 0.5, n + 2, z["dist"], z["prox"], GC[z["grade"]],
             f'★ {z["grade"]} DEMAND {z["dist"]:.1f} - {z["prox"]:.1f}  (score {z["score"]}/10)', n=n, below=True, alpha=0.28)
    for lvl, lab, ls in [(tr["mid"], "50%", "--"), (tr["hi"], "100%", ":"), (tr["lo"], "0%", ":")]:
        ax.axhline(lvl, color="#6b7280", ls=ls, lw=1.0 * FS, zorder=1)
        ax.text(0.5, lvl, f" {lab} ", color="#4b5563", fontsize=8 * FS, va="bottom", zorder=5)
    st = tr.get("st")
    if st and SHOW_SWING_LABELS:
        Hs, Ls = full["High"].values, full["Low"].values
        for i, lb in st["labels"]:
            if i >= off:
                y = Hs[i] if lb in ("HH", "LH") else Ls[i]
                ax.annotate(lb, (i - off, y), textcoords="offset points", xytext=(0, 6 if lb in ("HH", "LH") else -12),
                            ha="center", fontsize=8 * FS, color="#16a34a" if lb in ("HH", "HL") else "#dc2626")
    draw_trend_changes(ax, full, tf, off)
    ax.axhline(r["Stop"], color="#dc2626", lw=1.2 * FS, zorder=4)
    ax.axhline(r["1:2 target"], color="#16a34a", lw=1.2 * FS, ls="-.", zorder=4)
    price_tag(ax, r["Stop"], f'SL {r["Stop"]:.1f}', "#dc2626", n + 0.5)
    price_tag(ax, r["1:2 target"], f'1:2 {r["1:2 target"]:.1f}', "#16a34a", n + 0.5)
    price_tag(ax, r["Close"], f'{r["Close"]:.1f}', "#111827", n + 0.5)
    finish(ax, fig, df, tf,
           f'{r["Symbol"]} ({tf})   {r["Grade"]} zone {r["Zone bottom"]}-{r["Zone top"]}   score {r["Zone score"]}/10   close {r["Close"]}   {r["Status"]} {r["Distance %"]}%',
           [z["dist"], z["prox"], r["Stop"], r["1:2 target"], tr["mid"]],
           f'{r["Symbol"]}_{tf.replace(" ", "")}.png')

CHART_TF = {"YIT": "Quarterly", "HYIT": "Monthly", "QIT": "Monthly", "MIT": "Weekly", "WIT": "Daily"}

def chart_income(r):
    dfs = r["_dfs"]
    view_tf = CHART_TF[r["Trade"]]
    if view_tf not in dfs or not len(dfs[view_tf]):
        view_tf = r["_etf"]
    full = dfs[view_tf]
    loc_date = dfs[r["_loc_tf"]].index[r["_loc"]["start"]]
    k0 = int(np.searchsorted(full.index.values, np.datetime64(loc_date))) - 3
    start = window_start(len(full), view_tf, k0)
    df = full.iloc[start:]
    n = len(df)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    x = draw_candles(ax, df)
    loc, ex = r["_loc"], r["_ex"]
    lx = max(int(np.searchsorted(df.index.values, np.datetime64(loc_date))), 0)
    ex_date = dfs[r["_etf"]].index[ex["start"]]
    exx = max(int(np.searchsorted(df.index.values, np.datetime64(ex_date))), 0)
    zone_box(ax, lx - 0.5, n + 2, loc["dist"], loc["prox"], "#7c3aed",
             f'LOCATION {SHORT[r["_loc_tf"]]} {loc["dist"]:.1f} - {loc["prox"]:.1f}', alpha=0.14, n=n)
    zone_box(ax, exx - 0.5, n + 2, ex["dist"], ex["prox"], "#16a34a",
             f'EXECUTION {SHORT[r["_etf"]]} {ex["dist"]:.1f} - {ex["prox"]:.1f}  (score {ex["score"]})', alpha=0.30, n=n, below=True)
    ax.axhline(r["Stop"], color="#dc2626", lw=1.2 * FS, zorder=4)
    ax.axhline(r["1:2 target"], color="#16a34a", lw=1.2 * FS, ls="-.", zorder=4)
    price_tag(ax, r["Stop"], f'SL {r["Stop"]:.1f}', "#dc2626", n + 0.5)
    price_tag(ax, r["1:2 target"], f'1:2 {r["1:2 target"]:.1f}', "#16a34a", n + 0.5)
    price_tag(ax, r["Close"], f'{r["Close"]:.1f}', "#111827", n + 0.5)
    draw_trend_changes(ax, full, view_tf, start)
    finish(ax, fig, df, view_tf,
           f'{r["Trade"]}  {r["Symbol"]}   location {SHORT[r["_loc_tf"]]} + execution {SHORT[r["_etf"]]}   close {r["Close"]}   {r["Status"]} {r["Distance %"]}%   ({view_tf} chart)',
           [loc["dist"], loc["prox"], ex["dist"], ex["prox"], r["Stop"], r["1:2 target"]],
           f'{r["Trade"]}_{r["Symbol"]}.png')

def chart_setup(r):
    full = r["_df"]; tf = r["Timeframe"]
    z = r.get("_zone")
    earliest = r.get("_lvl_i", None)
    if z is not None:
        earliest = min(x for x in [earliest, z["start"]] if x is not None)
    off = window_start(len(full), tf, earliest_needed(full, tf, (earliest or len(full)) - 3))
    df = full.iloc[off:]; n = len(df)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    draw_candles(ax, df)
    levels = []
    if r["_kind"] == "breakout":
        lv = r["_level"]; j = r["_j"] - off
        ax.hlines(lv, max(r["_lvl_i"] - off, 0), n + 2, colors="#2563eb", lw=1.8 * FS, zorder=4)
        ax.text(max(r["_lvl_i"] - off, 0), lv, f' RESISTANCE {lv:.1f} ', color="#2563eb", fontsize=8.5 * FS,
                fontweight="bold", va="bottom", zorder=6)
        if 0 <= j < n:
            ax.axvspan(j - 0.5, j + 0.5, color="#2563eb", alpha=0.10, zorder=0)
            ax.annotate(f'BREAKOUT\n{r["Breakout candle"]}', (j, df["High"].iloc[j]), textcoords="offset points",
                        xytext=(0, 10), ha="center", fontsize=8 * FS, color="#2563eb", fontweight="bold", zorder=7)
        levels += [lv, float(df["High"].max()) * 1.07]          # headroom for the BREAKOUT label
        title = f'{r["Symbol"]} ({tf})  BREAKOUT above {lv:.1f}  {r["Breakout type"]}  volume {r["Volume x avg"]}x  close {r["Close"]}'
    else:
        title = f'{r["Symbol"]} ({tf})  {r["Setup"]}  zone {r["Zone"]}  close {r["Close"]}'
    if z is not None:
        potential = z.get("potential")
        col = "#ca8a04" if potential else "#16a34a"
        x0 = max(z["start"] - off, 0) - 0.5
        if potential:
            ax.add_patch(Rectangle((x0, z["dist"]), n + 2 - x0, z["prox"] - z["dist"], facecolor=col, alpha=0.30,
                                   edgecolor=col, lw=2.2, ls="--", zorder=2))
            ax.text(x0 - 1, (z["dist"] + z["prox"]) / 2, f' POSSIBLE ZONE {z["dist"]:.1f}-{z["prox"]:.1f} ► ', color=col,
                    fontsize=8.5 * FS, fontweight="bold", ha="right", va="center", zorder=6,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=col, lw=0.8, alpha=0.9))
            trg = r["Trigger (close above)"]
            ax.axhline(trg, color=col, lw=1.4 * FS, ls=":", zorder=4)
            price_tag(ax, trg, f"TRIGGER {trg:.1f}", col, n + 0.5)
            levels.append(trg)
        else:
            zone_box(ax, x0, n + 2, z["dist"], z["prox"], col,
                     f'NEW ZONE {z["dist"]:.1f}-{z["prox"]:.1f}' + (f'  ({z.get("grade")})' if z.get("grade") not in (None, "-") else ""),
                     n=n, below=True, alpha=0.25)
        if "Stop" in r:
            ax.axhline(r["Stop"], color="#dc2626", lw=1.2 * FS, zorder=4)
            price_tag(ax, r["Stop"], f'SL {r["Stop"]:.1f}', "#dc2626", n + 0.5)
            ax.axhline(r["1:2 target"], color="#16a34a", lw=1.2 * FS, ls="-.", zorder=4)
            price_tag(ax, r["1:2 target"], f'1:2 {r["1:2 target"]:.1f}', "#16a34a", n + 0.5)
            levels += [z["dist"], z["prox"], r["Stop"], r["1:2 target"]]
    price_tag(ax, r["Close"], f'{r["Close"]:.1f}', "#111827", n + 0.5)
    draw_trend_changes(ax, full, tf, off)
    finish(ax, fig, df, tf, title, levels, f'{r["Symbol"]}_{tf.replace(" ", "")}_{r["_kind"]}.png')

def chart_prebreakout(r):
    full = r["_df"]; tf = r["Timeframe"]; n_all = len(full)
    s0 = n_all - r["_w"]
    off = window_start(n_all, tf, earliest_needed(full, tf, max(s0 - 2 * r["_w"], 0)))
    df = full.iloc[off:]; n = len(df)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    draw_candles(ax, df)
    x0 = s0 - off - 0.5
    ax.add_patch(Rectangle((x0, r["_lo"]), n - x0 + 1.5, r["_hi"] - r["_lo"], facecolor="#2563eb", alpha=0.08,
                           edgecolor="#2563eb", lw=1.4, ls="--", zorder=1))
    ax.text(x0 + 0.5, r["_lo"], f' BASE {r["_w"]} candles  ({r["Range width %"]}% range) ', color="#1d4ed8",
            fontsize=8.5 * FS, fontweight="bold", va="top", zorder=6,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    ax.hlines(r["Breakout trigger"], x0, n + 2, colors="#2563eb", lw=2.0 * FS, zorder=4)
    ax.hlines(r["_l3"], n - max(r["_w"] // 3, 2) - 0.5, n + 2, colors="#ca8a04", lw=1.2 * FS, ls="--", zorder=4)
    ax.axhline(r["Stop"], color="#dc2626", lw=1.2 * FS, zorder=4)
    ax.axhline(r["1:2 target"], color="#16a34a", lw=1.2 * FS, ls="-.", zorder=4)
    price_tag(ax, r["Breakout trigger"], f'BUY ABOVE {r["Breakout trigger"]:.1f}', "#2563eb", n + 0.5)
    price_tag(ax, r["Stop"], f'SL {r["Stop"]:.1f}', "#dc2626", n + 0.5)
    price_tag(ax, r["1:2 target"], f'1:2 {r["1:2 target"]:.1f}', "#16a34a", n + 0.5)
    price_tag(ax, r["Close"], f'{r["Close"]:.1f}', "#111827", n + 0.5)
    draw_trend_changes(ax, full, tf, off)
    finish(ax, fig, df, tf,
           f'{r["Symbol"]} ({tf})  READY TO BREAK OUT  {r["Grade"]} ({r["Readiness"]}/10)  {r["Below trigger %"]}% below trigger  close {r["Close"]}',
           [r["_lo"], r["Breakout trigger"], r["Stop"], r["1:2 target"]],
           f'{r["Symbol"]}_{tf.replace(" ", "")}_prebreakout.png')

if SCAN_MODE == "Ready to break out":
    for r in sorted(results, key=lambda r: -r["Readiness"])[:SHOW_CHARTS]:
        chart_prebreakout(r)
elif SCAN_MODE in ("Breakouts", "New zones forming"):
    for r in results[:SHOW_CHARTS]:
        chart_setup(r)
elif SCAN_MODE == "Income trades":
    order = {k: i for i, k in enumerate(INCOME_TRADES)}
    ordered = sorted(results, key=lambda r: (order[r["Trade"]], -r["Exec score"], r["Distance %"]))
    for r in ordered[:SHOW_CHARTS]:
        chart_income(r)
else:
    ordered = sorted(results, key=lambda r: (-r["Zone score"], r["Distance %"]))
    for r in ordered[:SHOW_CHARTS]:
        chart(r)