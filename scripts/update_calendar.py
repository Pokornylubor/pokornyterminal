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
    if val is None or val == "":
        return None
    try:
        return float(val)
    except Exception:
        return None


def is_junk_ticker(tkr: str, user_set: set[str]) -> bool:
    if tkr in user_set:
        return False
    if not re.fullmatch(r"[A-Z0-9]{1,5}", tkr):
        return True
    if len(tkr) == 5 and tkr.isalpha() and tkr[-1] in ("F", "Y", "W", "U", "R"):
        return True
    return False


def fetch_finnhub_earnings(start_str: str, end_str: str, user_set: set[str]) -> tuple[dict[str, dict], str]:
    api_key = os.environ.get("FINNHUB_API_KEY", "").strip()
    if not api_key:
        return {}, "MISSING_FINNHUB_API_KEY"

    url = f"https://finnhub.io/api/v1/calendar/earnings?from={start_str}&to={end_str}&token={api_key}"
    try:
        r = requests.get(url, timeout=20)
        if r.status_code != 200:
            return {}, f"HTTP_{r.status_code}"
        rows = r.json().get("earningsCalendar") or []
    except Exception as e:
        return {}, f"ERR_{e}"

    by_ticker: dict[str, dict] = {}
    for row in rows:
        tkr = str(row.get("symbol") or "").strip().upper()
        d_str = str(row.get("date") or "").strip()
        if not tkr or not d_str or not (start_str <= d_str <= end_str):
            continue
        if is_junk_ticker(tkr, user_set):
            continue

        hr = str(row.get("hour") or "").strip().lower()
        sess = "BMO" if hr == "bmo" else "AMC"

        eps_act = parse_float(row.get("epsActual"))
        eps_est = parse_float(row.get("epsEstimate"))
        rev_act = parse_float(row.get("revenueActual"))
        rev_est = parse_float(row.get("revenueEstimate"))
        rev_num = rev_act or rev_est or 0.0

        has_coverage = (eps_est is not None) or (rev_est is not None) or (eps_act is not None)
        if tkr not in user_set and (not has_coverage or (hr == "" and rev_num < 100_000_000)):
            continue

        by_ticker[tkr] = {
            "date": d_str,
            "ticker": tkr,
            "name": tkr,
            "session": sess,
            "eps_act": eps_act,
            "eps_est": eps_est,
            "rev_act": rev_act,
            "rev_est": rev_est,
            "market_cap": rev_num * 10.0 if rev_num > 0 else 0.0,
            "num_ests": 1 if has_coverage else 0,
        }
    return by_ticker, "OK"


def enrich_user_tickers(by_ticker: dict[str, dict], start_str: str, end_str: str, user_tickers: list[str]) -> None:
    ny_tz = ZoneInfo("America/New_York")
    for tkr in user_tickers:
        try:
            ed = yf.Ticker(tkr).get_earnings_dates(limit=6)
            if ed is None or ed.empty:
                continue
            idx = ed.index.tz_convert(ny_tz).tz_localize(None) if ed.index.tz else ed.index
            ed.index = idx
            for dt_i, row in ed.iterrows():
                d_s = dt_i.strftime("%Y-%m-%d")
                if start_str <= d_s <= end_str:
                    mins = dt_i.hour * 60 + dt_i.minute
                    sess = "BMO" if (0 < mins < 9 * 60 + 30) else "AMC"
                    existing = by_ticker.get(tkr, {})
                    by_ticker[tkr] = {
                        "date": d_s,
                        "ticker": tkr,
                        "name": existing.get("name") or tkr,
                        "session": existing.get("session") or sess,
                        "eps_act": existing.get("eps_act") if existing.get("eps_act") is not None else parse_float(row.get("Reported EPS")),
                        "eps_est": existing.get("eps_est") if existing.get("eps_est") is not None else parse_float(row.get("EPS Estimate")),
                        "rev_act": existing.get("rev_act"),
                        "rev_est": existing.get("rev_est"),
                        "market_cap": max(existing.get("market_cap", 0.0), 1e12),
                        "num_ests": max(existing.get("num_ests", 0), 10),
                    }
        except Exception as e:
            print(f"[yfinance {tkr}] {e}")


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

                events.append(
                    {
                        "date": dt_prg.strftime("%Y-%m-%d"),
                        "time": "All Day" if imp == "HOLIDAY" else dt_prg.strftime("%H:%M"),
                        "ccy": str(ev.get("country") or "").strip().upper(),
                        "impact": imp,
                        "event": title,
                        "actual": str(ev.get("actual") or "").strip(),
                        "forecast": str(ev.get("forecast") or "").strip(),
                        "previous": str(ev.get("previous") or "").strip(),
                    }
                )
        except Exception as e:
            print(f"[Macro {u}] {e}")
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
    start_str = start_dt.strftime("%Y-%m-%d")
    end_str = end_dt.strftime("%Y-%m-%d")

    user_tickers = load_user_tickers()
    user_set = set(user_tickers)

    earn_map, status = fetch_finnhub_earnings(start_str, end_str, user_set)
    print(f"[Finnhub] status={status} count={len(earn_map)}")
    enrich_user_tickers(earn_map, start_str, end_str, user_tickers)

    earn_list = sorted(earn_map.values(), key=lambda x: (x["date"], -(x.get("market_cap") or 0.0), x["ticker"]))
    if earn_list or not os.path.exists(EARNINGS_FILE):
        with open(EARNINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {"updated_at": now_prg.strftime("%d.%m.%Y %H:%M"), "source": status, "items": earn_list},
                f,
                indent=2,
                ensure_ascii=False,
            )

    macro_list = fetch_macro_calendar()
    print(f"[Macro] count={len(macro_list)}")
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