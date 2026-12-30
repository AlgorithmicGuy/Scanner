"""Runs the scans in alerts_config.py and sends Telegram / email alerts for NEW stocks near their zone.
Used by the GitHub Actions schedule (.github/workflows/scan.yml); can also be run by hand: python run_alerts.py"""
import datetime, json, os, sys, traceback
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
from alerts_config import SCANS, ALERT_PCT, REALERT_AFTER_DAYS, CHANNELS, INCLUDE_CHARTS, COMMON

STATE_FILE = os.path.join(HERE, "alerts_state.json")
CORE = {n: open(os.path.join(HERE, "core", f), encoding="utf-8").read() for n, f in [
    ("settings", "1_settings.py"), ("logic", "2_logic.py"), ("stocklist", "3_stocklist.py"),
    ("scan", "4_scan.py"), ("charts", "5_charts.py"), ("send", "6_send.py")]}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
today = datetime.datetime.now(IST).date()


def distance_of(r):
    """How far price is from the entry, in % (0 = inside the zone). None = event alert (always send)."""
    kind = r.get("_kind")
    if kind == "prebreakout":
        return float(r["Below trigger %"])
    if kind in ("breakout", "forming"):
        return None
    if r.get("Status") == "INSIDE zone":
        return 0.0
    try:
        return float(r["Distance %"])
    except Exception:
        return None


def alert_key(scan_name, g, r):
    kind = r.get("_kind", "zone")
    entry = (r.get("Breakout trigger") or r.get("Entry") or r.get("Zone top") or r.get("Retest entry")
             or r.get("Breakout level") or 0)
    tf = r.get("Timeframe", r.get("Trade", ""))
    return f'{scan_name}|{tf}|{r["Symbol"]}|{kind}|{float(entry):.1f}'


def run_scan(scan, state):
    g = {"__name__": "scanner"}
    exec(CORE["settings"], g)
    g.update(COMMON)
    g.update(scan["settings"])
    exec(CORE["logic"], g)
    try:
        exec(CORE["stocklist"], g)
    except SystemExit as e:
        print("  stock list problem:", e)
        return 0
    exec(CORE["scan"], g)
    results = g.get("results", [])
    picks = []
    for r in results:
        d = distance_of(r)
        if d is not None and d > ALERT_PCT:
            continue
        key = alert_key(scan["name"], g, r)
        if key in state:
            continue
        picks.append((key, r))
    print(f'  {len(results)} match(es), {len(picks)} new alert(s)')
    if not picks:
        return 0
    g["results"] = [r for _, r in picks]
    os.makedirs("charts", exist_ok=True)
    if INCLUDE_CHARTS:
        exec(CORE["charts"], g)
        plt.close("all")
    exec(CORE["send"], g)
    g["SCAN_MODE"] = f'{scan["name"]} alert'
    sel = [r for _, r in picks]
    msgs = []
    if "telegram" in CHANNELS:
        msgs.append(g["send_telegram"](sel, INCLUDE_CHARTS))
    if "email" in CHANNELS:
        msgs.append(g["send_email"](sel, INCLUDE_CHARTS))
    for m in msgs:
        print("  " + m)
    if any(m.startswith("✅") for m in msgs):
        for key, _ in picks:
            state[key] = today.isoformat()
        return len(picks)
    return 0


def main():
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            state = json.load(open(STATE_FILE))
        except Exception:
            state = {}
    state = {k: v for k, v in state.items()
             if (today - datetime.date.fromisoformat(v)).days <= REALERT_AFTER_DAYS}
    total = 0
    for scan in SCANS:
        print(f'\n=== {scan["name"]} ===')
        try:
            total += run_scan(scan, state)
        except Exception:
            traceback.print_exc()
    json.dump(dict(sorted(state.items())), open(STATE_FILE, "w"), indent=1)
    print(f"\nDone: {total} alert(s) sent, {len(state)} remembered.")


if __name__ == "__main__":
    main()
