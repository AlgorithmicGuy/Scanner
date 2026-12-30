# =====================  What to watch  =====================
# Each scan runs the same rules as the Colab notebook. Any setting from core/1_settings.py can be changed here.
# Setting names and values are exactly the same as in the notebook's Settings cell.

SCANS = [
    {
        "name": "Weekly demand zones",
        "settings": {
            "SCAN_MODE": "Trend + zone",
            "TIMEFRAME": "Weekly",
            "STOCK_LIST": "Nifty 500",
            "MIN_ZONE_GRADE": "A",
            "DISTANCE_PCT": 5.0,
        },
    },
    {
        "name": "Ready to break out (weekly)",
        "settings": {
            "SCAN_MODE": "Ready to break out",
            "TIMEFRAME": "Weekly",
            "STOCK_LIST": "Nifty 500",
            "MIN_READINESS": 7.0,
        },
    },
    # More examples (remove the # to switch on):
    # {"name": "Monthly zones", "settings": {"SCAN_MODE": "Trend + zone", "TIMEFRAME": "Monthly", "STOCK_LIST": "Nifty 200", "DISTANCE_PCT": 8.0}},
    # {"name": "MIT income trades", "settings": {"SCAN_MODE": "Income trades", "TRADE_TYPE": "MIT", "STOCK_LIST": "Nifty 500"}},
    # {"name": "My watchlist", "settings": {"SCAN_MODE": "Trend + zone", "TIMEFRAME": "Daily", "STOCK_LIST": "Custom list", "CUSTOM_SYMBOLS": "RELIANCE, NIACL, LTM"}},
]

# =====================  When to alert  =====================
# Alert when price is within this % of the entry (zone top / breakout trigger), or inside the zone.
ALERT_PCT = 3.0
# Same stock + same zone is alerted only once; it can alert again after this many days.
REALERT_AFTER_DAYS = 30

# =====================  How to alert  =====================
CHANNELS = ["telegram"]        # "telegram", "email", or both: ["telegram", "email"]
INCLUDE_CHARTS = True          # attach the chart of each alerted stock

# Settings applied to every scan (e.g. your position sizing for the messages)
COMMON = {
    "REQUIRE_UPTREND": True,           # only stocks in an uptrend on the timeframe each scan uses
    "UPTREND_TYPE": "Swing",           # or "Swing + internal" (stricter)
    "CAPITAL": 100000,
    "RISK_PCT": 1.0,
    "SHOW_CHARTS": 30,
    "CHART_SIZE": "Large",
}
