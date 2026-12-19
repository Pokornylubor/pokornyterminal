import json
import os
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import yfinance as yf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
WATCHLIST_FILE = os.path.join(BASE_DIR, "watchlist.json")
EARNINGS_FILE = os.path.join(DATA_DIR, "earnings_calendar.json")
MACRO_FILE = os.path.join(DATA_DIR, "macro_calendar.json")

os.makedirs(DATA_DIR, exist_ok=True)

HEADERS_NASDAQ = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://www.nasdaq.com",
    "Referer": "https://www.nasdaq.com/",
}

HEADERS_FF = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json, */*",
}


def load_user_tickers() -> list[str]:
    if not os.path.exists(WATCHLIST_FILE):
        return []
    try:
        with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        port = [str(x).upper().strip() for x in data.get("portfolio", []) if x]
        wl = [str(x).upper().strip() for x in data.get("watchlist", []) if x]
        return list(dict.fromkeys(port + wl))
    except Exception:
        return []


def parse_float(val):
    if val is None:
        return None
    s = str(val).replace("$", "").replace(",", "").replace("%", "").strip()
    if not s or s in ("N/A", "--", "-", "—"):
        return None
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    try:
        return float(s)
    except Exception:
        return None


def parse_int(val) -> int:
    f = parse_float(val)
    return int(f) if f is not None else 0


def parse_session(raw_time: str) -> str:
    t = str(raw_time or "").lower()
    if "pre" in t or "before" in t or "bmo" in t:
        return "BMO"
    if "after" in t or "amc" in t:
        return "AMC"
    return "AMC"


def is_junk_ticker(tkr: str, user_set: set[str]) -> bool:
    if tkr in user_set:
        return False
    if not re.fullmatch(r"[A-Z0-9]{1,5}", tkr):
        return True
    if len(tkr) == 5 and tkr.isalpha() and tkr[-1] in ("F", "Y", "W", "U", "R"):
        return True
    return False


def fetch_nasdaq_earnings(start_date, end_date, user_set: set[str]) -> dict[str, dict]:
    by_key: dict[str, dict] = {}
    cur = start_date
    while cur <= end_date:
        if cur.weekday() < 5:  # Po–Pá
            d_str = cur.strftime("%Y-%m-%d")
            try:
                r = requests.get(
                    f"https://api.nasdaq.com/api/calendar/earnings?date={d_str}",
                    headers=HEADERS_NASDAQ,
                    timeout=12,
                )
                if r.status_code == 200:
                    rows = (r.json().get("data") or {}).get("rows") or []
                    for row in rows:
                        tkr = str(row.get("symbol") or "").strip().upper()
                        if is_junk_ticker(tkr, user_set):
                            continue
                        mcap = parse_float(row.get("marketCap")) or 0.0
                        ests = parse_int(row.get("noOfEsts"))
                        # Vyřadit mikro-firmy bez pokrytí analytiků (pokud nejsou ve Watchlistu)
                        if tkr not in user_set and mcap < 100_000_000 and ests < 2:
                            continue
                        by_key[tkr] = {
                            "date": d_str,
                            "ticker": tkr,
                            "name": str(row.get("name") or tkr).strip(),
                            "session": parse_session(row.get("time")),
                            "eps_act": parse_float(row.get("eps")),
                            "eps_est": parse_float(row.get("epsForecast")),
                            "market_cap": mcap,
                            "num_ests": ests,
                        }
            except Exception as e:
                print(f"[Nasdaq {d_str}] Error: {e}")
            time.sleep(0.25)
        cur += timedelta(days=1)
    return by_key


def enrich_user_tickers(by_key: dict[str, dict], start_str: str, end_str: str, user_tickers: list[str]) -> None:
    ny_tz = ZoneInfo("America/New_York")
    for tkr in user_tickers:
        try:
            tk = yf.Ticker(tkr)
            ed = tk.get_earnings_dates(limit=6)
            if ed is None or ed.empty:
                continue
            idx = ed.index.tz_convert(ny_tz).tz_localize(None) if ed.index.tz else ed.index
            ed.index = idx
            for dt_i, row in ed.iterrows():
                d_s = dt_i.strftime("%Y-%m-%d")
                if start_str <= d_s <= end_str:
                    mins = dt_i.hour * 60 + dt_i.minute
                    sess = "BMO" if (0 < mins < 9 * 60 + 30) else "AMC"
                    existing = by_key.get(tkr, {})
                    by_key[tkr] = {
                        "date": d_s,
                        "ticker": tkr,
                        "name": existing.get("name") or tkr,
                        "session": existing.get("session") or sess,
                        "eps_act": parse_float(row.get("Reported EPS")) if existing.get("eps_act") is None else existing.get("eps_act"),
                        "eps_est": parse_float(row.get("EPS Estimate")) if existing.get("eps_est") is None else existing.get("eps_est"),
                        "market_cap": max(existing.get("market_cap", 0.0), 1e12),
                        "num_ests": max(existing.get("num_ests", 0), 10),
                    }
        except Exception as e:
            print(f"[yfinance {tkr}] Error: {e}")


def fetch_macro_calendar() -> list[dict]:
    prg_tz = ZoneInfo("Europe/Prague")
    urls = [
        "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
        "https://nfs.faireconomy.media/ff_calendar_nextweek.json",
    ]
    events: list[dict] = []
    for u in urls:
        try:
            r = requests.get(u, headers=HEADERS_FF, timeout=15)
            if r.status_code != 200:
                print(f"[Macro {u}] HTTP {r.status_code}")
                continue
            data = r.json()
            if not isinstance(data, list):
                continue
            for ev in data:
                title = str(ev.get("title") or "").strip()
                if not title:
                    continue
                dt_p = pd.to_datetime(ev.get("date"), utc=True, errors="coerce")
                if pd.isna(dt_p):
                    continue
                dt_prg = dt_p.tz_convert(prg_tz)
                imp_raw = str(ev.get("impact") or "").strip().lower()
                if "high" in imp_raw:
                    imp = "HIGH"
                elif "medium" in imp_raw:
                    imp = "MEDIUM"
                elif "holiday" in imp_raw:
                    imp = "HOLIDAY"
                else:
                    imp = "LOW"

                t_disp = "All Day" if imp == "HOLIDAY" else dt_prg.strftime("%H:%M")
                events.append(
                    {
                        "date": dt_prg.strftime("%Y-%m-%d"),
                        "time": t_disp,
                        "ccy": str(ev.get("country") or "").strip().upper(),
                        "impact": imp,
                        "event": title,
                        "actual": str(ev.get("actual") or "").strip(),
                        "forecast": str(ev.get("forecast") or "").strip(),
                        "previous": str(ev.get("previous") or "").strip(),
                    }
                )
        except Exception as e:
            print(f"[Macro {u}] Error: {e}")
        time.sleep(1.0)

    seen = set()
    uniq = []
    for e in events:
        k = (e["date"], e["time"], e["ccy"], e["event"])
        if k not in seen:
            seen.add(k)
            uniq.append(e)
    uniq.sort(key=lambda x: (x["date"], x["time"], x["ccy"], x["event"]))
    return uniq


def main():
    now_prg = datetime.now(ZoneInfo("Europe/Prague"))
    curr_mon = now_prg.date() - timedelta(days=now_prg.weekday())
    start_dt = curr_mon - timedelta(weeks=1)
    end_dt = curr_mon + timedelta(weeks=2, days=6)

    user_tickers = load_user_tickers()
    user_set = set(user_tickers)

    print(f"Fetching earnings {start_dt} -> {end_dt}...")
    earn_map = fetch_nasdaq_earnings(start_dt, end_dt, user_set)
    enrich_user_tickers(earn_map, start_dt.strftime("%Y-%m-%d"), end_dt.strftime("%Y-%m-%d"), user_tickers)
    earn_list = sorted(earn_map.values(), key=lambda x: (x["date"], -(x.get("market_cap") or 0.0), x["ticker"]))

    print(f"Earnings collected: {len(earn_list)}")
    with open(EARNINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {"updated_at": now_prg.strftime("%d.%m.%Y %H:%M"), "items": earn_list},
            f,
            indent=2,
            ensure_ascii=False,
        )

    print("Fetching macro calendar...")
    macro_list = fetch_macro_calendar()
    print(f"Macro events collected: {len(macro_list)}")
    if macro_list or not os.path.exists(MACRO_FILE):
        with open(MACRO_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {"updated_at": now_prg.strftime("%d.%m.%Y %H:%M"), "items": macro_list},
                f,
                indent=2,
                ensure_ascii=False,
            )


if __name__ == "__main__":
    main()