#@title 9. Send selected stocks to Email / Telegram
# One-time setup: open the 🔑 "Secrets" panel on the left in Colab, add these names, and switch "Notebook access" on.
#   Email (Gmail):  EMAIL_FROM = your Gmail address
#                   EMAIL_APP_PASSWORD = a Gmail *App password* (Google account > Security > App passwords), not your normal password
#                   EMAIL_TO = where to send (several allowed, separated by commas)
#   Telegram:       TELEGRAM_BOT_TOKEN = token from @BotFather
#                   TELEGRAM_CHAT_ID = your chat id (message your bot once, then ask @userinfobot or see the setup notes)
import os, io, html, smtplib, requests, datetime
from email.message import EmailMessage

def secret(name):
    try:
        from google.colab import userdata
        v = userdata.get(name)
        if v:
            return v.strip()
    except Exception:
        pass
    return os.environ.get(name, "").strip()

def _f(v):
    try:
        return f"{float(v):,.2f}"
    except Exception:
        return str(v)

def summary(r):
    s = _summary(r)
    if r.get("Trend check"):
        s["extra"] = f'Trend {r["Trend check"]} · ' + s["extra"]
    return s

def _summary(r):
    """Common fields for every scan mode."""
    kind = r.get("_kind")
    tf = r.get("Timeframe", r.get("_etf", ""))
    if kind == "prebreakout":
        return dict(name=r["Symbol"], tf=tf, setup=f'Ready to break out · {r["Grade"]} ({r["Readiness"]}/10)',
                    entry_label="Buy above", entry=r["Breakout trigger"], sl=r["Stop"], t2=r["1:2 target"], t3=r["1:3 target"],
                    status=f'{_f(r["Below trigger %"])}% below trigger', extra=f'Base {r["Base"]}, measured move {_f(r["Measured move"])}',
                    chart=f'{r["Symbol"]}_{tf.replace(" ", "")}_prebreakout.png', close=r["Close"])
    if kind in ("breakout", "forming"):
        setup = (f'Breakout above {_f(r["Breakout level"])} · {r["Breakout type"]} · volume {r["Volume x avg"]}x'
                 if kind == "breakout" else f'{r["Setup"]} · zone {r["Zone"]}')
        extra = (f'Trigger: close above {_f(r["Trigger (close above)"])}' if kind == "forming" and r.get("Trigger (close above)") not in (None, "-")
                 else (f'New zone {r.get("New zone", "-")}' if kind == "breakout" else f'Grade {r.get("Zone grade", "-")}'))
        return dict(name=r["Symbol"], tf=tf, setup=setup, entry_label="Retest entry", entry=r.get("Retest entry", "-"),
                    sl=r.get("Stop", "-"), t2=r.get("1:2 target", "-"), t3=r.get("1:3 target", "-"),
                    status=(f'{_f(r["Distance %"])}% above entry' if "Distance %" in r else ""), extra=extra,
                    chart=f'{r["Symbol"]}_{tf.replace(" ", "")}_{kind}.png', close=r["Close"])
    if "Trade" in r:
        return dict(name=r["Symbol"], tf=f'{r["Trade"]}', setup=f'{r["Trade"]} · score {r["Exec score"]}',
                    entry_label="Entry", entry=r["Entry"], sl=r["Stop"], t2=r["1:2 target"], t3=r["1:3 target"],
                    status=f'{r["Status"]} {_f(r["Distance %"])}%', extra=f'Location {r["Location"]} | Execution {r["Execution"]}',
                    chart=f'{r["Trade"]}_{r["Symbol"]}.png', close=r["Close"])
    return dict(name=r["Symbol"], tf=tf, setup=f'{r["Grade"]} demand zone {_f(r["Zone bottom"])}-{_f(r["Zone top"])} (score {r["Zone score"]}/10)',
                entry_label="Entry", entry=r["Zone top"], sl=r["Stop"], t2=r["1:2 target"], t3=r["1:3 target"],
                status=f'{r["Status"]} {_f(r["Distance %"])}%', extra=f'Trend up since {r["Trend since"]}, price at {r["Position in range %"]}% of range',
                chart=f'{r["Symbol"]}_{tf.replace(" ", "")}.png', close=r["Close"])

def text_block(s):
    return (f'{s["name"]} ({s["tf"]})\n{s["setup"]}\n'
            f'{s["entry_label"]}: {_f(s["entry"])} | SL: {_f(s["sl"])} | 1:2: {_f(s["t2"])} | 1:3: {_f(s["t3"])}\n'
            f'Close {_f(s["close"])} · {s["status"]}\n{s["extra"]}')

def html_block(s):
    row = lambda k, v, c="#111827": f'<tr><td style="color:#6b7280;padding:2px 10px 2px 0">{k}</td><td style="font-weight:600;color:{c}">{v}</td></tr>'
    return (f'<div style="border:1px solid #e5e7eb;border-radius:10px;padding:10px 12px;margin:10px 0">'
            f'<div style="font-size:17px;font-weight:700">{html.escape(s["name"])} <span style="color:#6b7280;font-weight:400">({html.escape(s["tf"])})</span></div>'
            f'<div style="color:#374151;margin:2px 0 6px">{html.escape(s["setup"])}</div><table style="font-size:14px">'
            + row(s["entry_label"], _f(s["entry"])) + row("Stop loss", _f(s["sl"]), "#b91c1c")
            + row("Target 1:2", _f(s["t2"]), "#15803d") + row("Target 1:3", _f(s["t3"]), "#15803d")
            + row("Close", f'{_f(s["close"])} · {html.escape(s["status"])}')
            + f'</table><div style="color:#6b7280;font-size:13px;margin-top:4px">{html.escape(s["extra"])}</div></div>')

NOTE = "Built from your scanner rules. Not a buy or sell recommendation: check each chart before trading."

def send_email(sel, with_charts):
    frm, pw, to = secret("EMAIL_FROM"), secret("EMAIL_APP_PASSWORD"), secret("EMAIL_TO")
    if not (frm and pw and to):
        return "❌ Email: add EMAIL_FROM, EMAIL_APP_PASSWORD and EMAIL_TO in Colab Secrets (🔑) first."
    msg = EmailMessage()
    msg["Subject"] = f"Scanner: {len(sel)} stock(s) · {SCAN_MODE} · {datetime.date.today():%d %b %Y}"
    msg["From"], msg["To"] = frm, to
    msg.set_content("\n\n".join(text_block(summary(r)) for r in sel) + "\n\n" + NOTE)
    msg.add_alternative(f'<div style="font-family:Arial,sans-serif;max-width:640px"><h2 style="margin:0 0 4px">{html.escape(SCAN_MODE)} scan</h2>'
                        + "".join(html_block(summary(r)) for r in sel)
                        + f'<p style="color:#6b7280;font-size:12px">{NOTE}</p></div>', subtype="html")
    if with_charts:
        for r in sel:
            p = os.path.join("charts", summary(r)["chart"])
            if os.path.exists(p):
                msg.add_attachment(open(p, "rb").read(), maintype="image", subtype="png", filename=os.path.basename(p))
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
            s.login(frm, pw)
            s.send_message(msg)
        return f"✅ Email sent to {to} ({len(sel)} stock(s))."
    except smtplib.SMTPAuthenticationError:
        return "❌ Email: login refused. Use a Gmail App password (needs 2-step verification on), not your normal password."
    except Exception as e:
        return f"❌ Email failed: {e}"

def send_telegram(sel, with_charts):
    tok, chat = secret("TELEGRAM_BOT_TOKEN"), secret("TELEGRAM_CHAT_ID")
    if not (tok and chat):
        return "❌ Telegram: add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in Colab Secrets (🔑) first."
    api = f"https://api.telegram.org/bot{tok}"
    try:
        header = f"📊 {SCAN_MODE} scan · {datetime.date.today():%d %b %Y} · {len(sel)} stock(s)"
        chunks, cur = [], header
        for r in sel:
            b = "\n\n" + text_block(summary(r))
            if len(cur) + len(b) > 3800:
                chunks.append(cur); cur = b.strip()
            else:
                cur += b
        chunks.append(cur + "\n\n" + NOTE)
        for ch in chunks:
            res = requests.post(f"{api}/sendMessage", data={"chat_id": chat, "text": ch}, timeout=30).json()
            if not res.get("ok"):
                return f'❌ Telegram: {res.get("description", "message refused")}'
        sent_photos = 0
        if with_charts:
            for r in sel:
                s_ = summary(r); p = os.path.join("charts", s_["chart"])
                if os.path.exists(p):
                    cap = f'{s_["name"]} ({s_["tf"]}) · {s_["entry_label"]} {_f(s_["entry"])} · SL {_f(s_["sl"])} · 1:2 {_f(s_["t2"])}'
                    with open(p, "rb") as fh:
                        requests.post(f"{api}/sendPhoto", data={"chat_id": chat, "caption": cap[:1000]},
                                      files={"photo": fh}, timeout=60)
                    sent_photos += 1
        return f"✅ Telegram sent ({len(sel)} stock(s)" + (f", {sent_photos} chart(s))" if with_charts else ")")
    except Exception as e:
        return f"❌ Telegram failed: {e}"
