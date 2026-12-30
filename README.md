# Demand Zone Scanner: automatic alerts

GitHub runs your scanner every 30 minutes during market hours (09:15–15:15 IST, Mon–Fri) and sends a
**Telegram and/or email alert when a NEW stock comes near its demand zone or breakout trigger**.
Each stock + zone is alerted once (again after 30 days if it is still there). Nothing runs on your phone.

Same rules as your Colab notebook. Alerts are not buy or sell recommendations: check the chart before trading.

---

## One-time setup (about 15 minutes, easiest on a computer)

### 1. Create the repository
1. Sign up / log in at **github.com**.
2. Click **+ → New repository**. Name it e.g. `zone-alerts`.
   - **Public** = unlimited free scan minutes (your code is visible; your passwords never are).
   - **Private** = 2,000 free minutes/month. Scanning the Nifty 500 every 30 min may use most of that;
     change the schedule to hourly (step 5) if you go private.
3. Click **Create repository**.

### 2. Upload the files
1. Unzip `zone_alerts_bot.zip` on your computer.
2. In the new repository click **Add file → Upload files**, drag in **everything inside the folder**
   (`core`, `.github`, `run_alerts.py`, `alerts_config.py`, `alerts_state.json`, `requirements.txt`, `README.md`),
   then **Commit changes**.
   - The `.github` folder can be hidden on Mac/Windows. If it did not upload: **Add file → Create new file**,
     type the name `.github/workflows/scan.yml`, paste the contents of that file, and commit.

### 3. Add your secrets (passwords never go in the files)
**Settings → Secrets and variables → Actions → New repository secret**, add:

| Name | Value |
|---|---|
| `TELEGRAM_BOT_TOKEN` | from **@BotFather** (`/newbot`) |
| `TELEGRAM_CHAT_ID` | send your bot any message, then ask **@userinfobot** for your id |
| `EMAIL_FROM` | your Gmail address (only if you use email) |
| `EMAIL_APP_PASSWORD` | a Gmail **App password**, not your normal password |
| `EMAIL_TO` | where to send (commas for several) |

### 4. Switch it on and test
1. Open the **Actions** tab → if asked, click **I understand my workflows, go ahead and enable them**.
2. Click **Demand zone alerts → Run workflow** to run a scan now.
3. Open the run to see the log ("N match(es), N new alert(s)"). Alerts arrive on Telegram / email.

---

## Change what it watches: `alerts_config.py`
Click the file → ✏️ edit → commit.
- `SCANS`: one block per scan. Any setting from the notebook works, with the same names
  (`SCAN_MODE`, `TIMEFRAME`, `STOCK_LIST`, `MIN_ZONE_GRADE`, `DISTANCE_PCT`, `TRADE_TYPE`, ...).
- `ALERT_PCT`: alert when price is within this % of the entry (zone top / breakout trigger) or inside the zone.
- `CHANNELS`: `["telegram"]`, `["email"]` or both.
- `REALERT_AFTER_DAYS`: how long before the same stock + zone can alert again.

## 5. Change how often: `.github/workflows/scan.yml`
The `cron` line uses UTC (IST − 5:30):
- every 30 min in market hours: `"15,45 3-9 * * 1-5"` (default)
- every hour: `"45 3-9 * * 1-5"`
- once a day after the close (16:00 IST): `"30 10 * * 1-5"`

## Good to know
- GitHub may start a scheduled run a few minutes late on busy days.
- Data comes from Yahoo Finance (free, sometimes ~15 min delayed). Weekly / monthly zones don't need tick-by-tick data.
- If the Nifty index list can't be downloaded from GitHub's servers, use `"STOCK_LIST": "Custom list"` with
  `"CUSTOM_SYMBOLS": "RELIANCE, TCS, ..."`.
- The bot saves its memory in `alerts_state.json` after each run. Delete its contents (leave `{}`) to re-alert everything.
- To pause alerts: **Actions → Demand zone alerts → ⋯ → Disable workflow**.
