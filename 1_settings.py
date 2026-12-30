# Default scanner settings (same as the Colab notebook). Override per scan in alerts_config.py.
#@title 2. Settings
# Keep only stocks in an uptrend on the SAME timeframe you scan
# (Daily scan -> daily uptrend, Weekly -> weekly, Monthly -> monthly; Income trades -> the location timeframe)
REQUIRE_UPTREND = True  #@param {type:"boolean"}
# "Swing" = major structure up (like the reference indicator's Swing UP); "Swing + internal" = stricter, both up
UPTREND_TYPE    = "Swing"  #@param ["Swing", "Swing + internal"]
SCAN_MODE      = "Trend + zone"  #@param ["Trend + zone", "Ready to break out", "Breakouts", "New zones forming", "Income trades"]
# ---- used by "Trend + zone" ----
TIMEFRAME      = "Daily"  #@param ["Daily", "Weekly", "Monthly", "Quarterly", "Half-yearly", "Yearly"]
# Optional: also require an uptrend (HH + HL) on a higher timeframe
HIGHER_TF_TREND = "None"  #@param ["None", "Weekly", "Monthly", "Quarterly", "Half-yearly", "Yearly"]
DISTANCE_PCT   = 5.0   #@param {type:"number"}
# 0 = automatic (Daily 5, Weekly 3, Monthly 2, Quarterly 2, Half-yearly 1, Yearly 1)
SWING_BARS     = 0     #@param {type:"integer"}
# How to decide the trend:
#  "Major swings"    = big-picture structure: trend flips only when price closes beyond the PROTECTED
#                      low/high (the pullback that started the last break). Small internal swings are ignored.
#  "Internal swings" = every 5-bar swing can flip the trend (more sensitive)
#  "Last two swings" = quick method (compare last 2 highs and last 2 lows)
TREND_METHOD   = "Major swings"  #@param ["Major swings", "Internal swings", "Last two swings"]
# A break counts on candle Close (recommended) or on Wick (high/low)
BREAK_BY       = "Close"  #@param ["Close", "Wick"]
# Daily history to load (more history = trend read from further back; slower)
DAILY_HISTORY  = "5y"  #@param ["2y", "5y", "10y", "max"]
LEGOUT_ATR     = 1.5   #@param {type:"number"}
MAX_BASE       = 3     #@param {type:"integer"}
FRESH_ONLY     = True  #@param {type:"boolean"}
INCLUDE_INSIDE = True  #@param {type:"boolean"}
SHOW_CHARTS    = 12    #@param {type:"integer"}
# Chart look: bigger size + fewer candles = easier to read on a phone
CHART_SIZE     = "Large"  #@param ["Normal", "Large", "Extra large"]
# Candles shown on each chart (0 = automatic: Daily 120, Weekly 100, Monthly 72, Quarterly 48, Half-yearly 30, Yearly 20)
CHART_CANDLES  = 0     #@param {type:"integer"}
# Also save every chart as a sharp PNG in the "charts" folder (open it from the Files panel and pinch-zoom)
SAVE_CHART_IMAGES = True  #@param {type:"boolean"}
# Chart window: recent candles only, or the whole loaded history (shows every trend change)
CHART_RANGE    = "Recent"  #@param ["Recent", "Whole history"]
MARK_TREND_CHANGES = True  #@param {type:"boolean"}
# How many of the latest trend changes to label (older ones are hidden to keep charts clean)
SHOW_LAST_CHANGES  = 2     #@param {type:"integer"}
# Reference-style structure drawing: zigzag through major swings + thin line at every broken level
DRAW_ZIGZAG        = True  #@param {type:"boolean"}
# Extra trend markings (off = clean chart: only zigzag + trend-change lines)
DRAW_BREAK_LINES   = False #@param {type:"boolean"}
SHOW_PROTECTED     = False #@param {type:"boolean"}
SHOW_STATUS_BOX    = False #@param {type:"boolean"}
SHOW_SWING_LABELS  = False #@param {type:"boolean"}
# Also require the internal (small-swing) trend to be up in "Trend + zone" mode
REQUIRE_INTERNAL_UP = False #@param {type:"boolean"}
# ---- used by "Ready to break out" (tight consolidation just under resistance; uses TIMEFRAME) ----
# max height of the consolidation range in % (0 = auto: Daily 15, Weekly 25, Monthly 35)
CONSOL_MAX_RANGE_PCT  = 0     #@param {type:"number"}
# price must be within this % below the range high
NEAR_TOP_PCT          = 5.0   #@param {type:"number"}
REQUIRE_PRIOR_UPTREND = True  #@param {type:"boolean"}
PRIOR_RUN_PCT         = 20.0  #@param {type:"number"}
# minimum readiness score (0-10)
MIN_READINESS         = 6.0   #@param {type:"number"}
STOP_BELOW            = "Last higher low"  #@param ["Last higher low", "Base low"]
# ---- used by "Breakouts" (uses TIMEFRAME; Weekly / Monthly work best) ----
# resistance = highest high of the last N candles (0 = auto: Daily 50, Weekly 26, Monthly 12, Quarterly 8)
BREAKOUT_LOOKBACK = 0     #@param {type:"integer"}
BREAKOUT_BODY_ATR = 1.0   #@param {type:"number"}
# breakout candle volume vs its 20-candle average (0 = ignore volume)
BREAKOUT_VOL_X    = 1.5   #@param {type:"number"}
# skip if price is already more than this % above the level
MAX_EXTENSION_PCT = 10.0  #@param {type:"number"}
# breakout must have happened in the last N candles (1 = the latest candle)
BREAKOUT_RECENT   = 2     #@param {type:"integer"}
# ---- used by "New zones forming" (uses TIMEFRAME) ----
# zone counts as "just formed" if its leg-out ended in the last N candles
FORMING_RECENT    = 2     #@param {type:"integer"}
# also list stocks sitting in a 1-3 candle base right now (zone may be born on the next candle)
FORMING_SHOW_BASES = True #@param {type:"boolean"}
FORMING_REQUIRE_UPTREND = True #@param {type:"boolean"}
# ---- used by "Income trades" (trend is ignored) ----
TRADE_TYPE        = "All"  #@param ["All", "YIT", "HYIT", "QIT", "MIT", "WIT"]
# WIT execution timeframes (intraday data from Yahoo: 60/240 min ~2 years, 75/125 min only ~60 days)
WIT_EXEC_DAILY    = True  #@param {type:"boolean"}
WIT_EXEC_240MIN   = True  #@param {type:"boolean"}
WIT_EXEC_125MIN   = True  #@param {type:"boolean"}
WIT_EXEC_75MIN    = True  #@param {type:"boolean"}
WIT_EXEC_60MIN    = True  #@param {type:"boolean"}
# Location zone: may have a longer base
LOCATION_MAX_BASE   = 6    #@param {type:"integer"}
LOCATION_LEGOUT_ATR = 1.0  #@param {type:"number"}
# Execution zone = best quality only
EXEC_MAX_BASE        = 3    #@param {type:"integer"}
# a base candle must be "boring": body <= this % of its range
EXEC_BASE_BODY_PCT   = 50   #@param {type:"integer"}
# the whole base (highest high - lowest low) must be tight: <= this x ATR
EXEC_BASE_MAX_ATR    = 1.0  #@param {type:"number"}
# first leg-out candle: green, body >= this x ATR, closes above the base high
EXEC_FIRST_CANDLE_ATR = 1.0 #@param {type:"number"}
# whole leg-out (1 or more strong green candles in a row): move from zone top >= this x ATR ...
EXEC_LEGOUT_TOTAL_ATR = 2.0 #@param {type:"number"}
# ... and >= this x the zone height (explosive move away from the base)
EXEC_LEGOUT_VS_ZONE  = 2.0  #@param {type:"number"}
LOCATION_FRESH_ONLY = True #@param {type:"boolean"}
EXEC_FRESH_ONLY     = True #@param {type:"boolean"}
# False = execution zone only needs to overlap the location zone; True = it must sit fully inside it
EXEC_INSIDE_LOCATION = False #@param {type:"boolean"}
# True = only setups price is approaching (within DISTANCE_PCT of execution zone) or inside
NEAR_ONLY           = True #@param {type:"boolean"}
# ---- Trade cards (information view) ----
CAPITAL        = 100000  #@param {type:"number"}
RISK_PCT       = 1.0     #@param {type:"number"}
# ---- Best demand zones ----
# Each zone gets a quality score (0-10) and a grade: A+ (8+), A (6.5+), B (5+), C
MIN_ZONE_GRADE   = "A"    #@param ["A+", "A", "B", "All"]
# Also draw the other valid fresh zones below price on the chart (faded, with their grade)
SHOW_OTHER_ZONES = True   #@param {type:"boolean"}
# Which stocks to scan
STOCK_LIST     = "Nifty 500"  #@param ["Nifty 50", "Nifty Next 50", "Nifty 100", "Nifty 200", "Nifty 500", "Nifty Total Market", "Nifty Midcap 50", "Nifty Midcap 100", "Nifty Midcap 150", "Nifty Smallcap 50", "Nifty Smallcap 100", "Nifty Smallcap 250", "Nifty Microcap 250", "Nifty Bank", "Nifty PSU Bank", "Nifty Private Bank", "Nifty Financial Services", "Nifty IT", "Nifty Auto", "Nifty Pharma", "Nifty Healthcare", "Nifty FMCG", "Nifty Metal", "Nifty Realty", "Nifty Media", "Nifty Energy", "Nifty Oil & Gas", "Nifty Consumer Durables", "Nifty Infrastructure", "Nifty Commodities", "Nifty PSE", "Nifty CPSE", "Nifty India Defence", "Nifty Chemicals", "Custom list"]
# Used when STOCK_LIST = "Custom list", e.g. "NIACL, SBIN, TCS"
CUSTOM_SYMBOLS = ""    #@param {type:"string"}