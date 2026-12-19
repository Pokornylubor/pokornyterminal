import json
import os
import random
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
import yfinance as yf

# --- INITIAL SETUP ---
st.set_page_config(
    page_title="POKORNY TERMINAL | KALENDÁŘ",
    layout="wide",
    initial_sidebar_state="collapsed",
)

aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = (
    os.path.dirname(aktualni_slozka)
    if os.path.basename(aktualni_slozka) == "pages"
    else aktualni_slozka
)
if hlavni_slozka not in sys.path:
    sys.path.append(hlavni_slozka)

WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
CALENDAR_CACHE_FILE = os.path.join(hlavni_slozka, "calendar_cache.json")

import menu

menu.vykresli_menu()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
]

# --- CSS (EARNINGS WHISPERS GRID + FOREX FACTORY MACRO) ---
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

.ew-board {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    background-color: #0D0F12;
    border: 1px solid #22262E;
    border-radius: 8px;
    overflow: hidden;
    margin: 12px 0 18px 0;
}
@media (max-width: 1100px) {
    .ew-board { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 650px) {
    .ew-board { grid-template-columns: 1fr; }
}
.ew-day-col {
    border-right: 1px solid #1E2229;
    min-height: 260px;
    display: flex;
    flex-direction: column;
}
.ew-day-col:last-child { border-right: none; }
.ew-day-title {
    text-align: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    font-weight: 700;
    color: #F4F4F5;
    padding: 8px 6px;
    background-color: #13161B;
    border-bottom: 1px solid #1E2229;
}
.ew-sessions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    flex: 1;
}
.ew-sess {
    padding: 8px 6px;
    border-right: 1px dashed #1E2229;
}
.ew-sess:last-child { border-right: none; }
.ew-sess-lbl {
    text-align: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    color: #71717A;
    margin-bottom: 8px;
    text-transform: uppercase;
}
.ew-card {
    background-color: #12151B;
    border: 1px solid #232730;
    border-radius: 6px;
    padding: 6px 5px;
    margin-bottom: 6px;
    text-align: center;
}
.ew-card-wl {
    border-color: rgba(251,191,36,0.55);
    background-color: rgba(251,191,36,0.06);
}
.ew-logo {
    width: 24px;
    height: 24px;
    object-fit: contain;
    border-radius: 4px;
    background: #181B20;
    margin: 0 auto 3px auto;
    display: block;
}
.ew-tkr {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 700;
    color: #60A5FA;
    line-height: 1.1;
}
.ew-nm {
    font-size: 0.64rem;
    color: #A1A1AA;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.2;
}
.ew-eps {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.62rem;
    color: #D4D4D8;
    margin-top: 2px;
}

.cal-day-hdr {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 20px 0 8px 0;
}
.cal-group-box {
    background-color: #0D0F12;
    border: 1px solid #1F2227;
    border-radius: 8px;
    overflow: hidden;
    margin-bottom: 14px;
}
.cal-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 16px;
    border-bottom: 1px solid #181B20;
    gap: 12px;
}
.cal-row:last-child { border-bottom: none; }
.cal-row:hover { background-color: #13161B; }
.cal-left {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
    flex: 1;
}
.cal-logo-fallback {
    width: 24px;
    height: 24px;
    border-radius: 5px;
    background-color: #181B20;
    border: 1px solid #272A30;
    color: #A1A1AA;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.cal-ticker {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.86rem;
    font-weight: 700;
    color: #60A5FA;
    min-width: 64px;
}
.cal-name {
    font-size: 0.86rem;
    color: #D4D4D8;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.cal-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    background-color: #181B20;
    border: 1px solid #272A30;
    color: #A1A1AA;
    flex-shrink: 0;
}
.cal-badge-bmo {
    color: #38BDF8;
    border-color: rgba(56,189,248,0.35);
    background-color: rgba(56,189,248,0.10);
}
.cal-badge-amc {
    color: #C084FC;
    border-color: rgba(192,132,252,0.35);
    background-color: rgba(192,132,252,0.10);
}
.cal-right {
    display: flex;
    align-items: center;
    gap: 14px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.80rem;
    flex-shrink: 0;
}
.cal-dot-high { width: 8px; height: 8px; border-radius: 50%; background-color: #EF4444; display: inline-block; flex-shrink: 0; }
.cal-dot-med  { width: 8px; height: 8px; border-radius: 50%; background-color: #F59E0B; display: inline-block; flex-shrink: 0; }
.cal-dot-low  { width: 8px; height: 8px; border-radius: 50%; background-color: #EAB308; display: inline-block; flex-shrink: 0; }
.cal-ccy {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 700;
    color: #A1A1AA;
    background-color: #181B20;
    border: 1px solid #272A30;
    border-radius: 4px;
    padding: 1px 6px;
    min-width: 38px;
    text-align: center;
}
.cal-mac-time { color: #71717A; min-width: 62px; text-align: right; }
.cal-mac-act  { color: #F4F4F5; font-weight: 700; min-width: 62px; text-align: right; }
.cal-mac-fcst { color: #D4D4D8; min-width: 86px; text-align: right; }
.cal-mac-prev { color: #71717A; min-width: 86px; text-align: right; }
.cal-legend-box {
    background-color: #0D0F12;
    border: 1px solid #1F2227;
    border-radius: 8px;
    padding: 10px 14px;
    margin: 10px 0 14px 0;
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    font-size: 0.80rem;
    color: #A1A1AA;
}
.cal-legend-item { display: flex; align-items: center; gap: 7px; }
.cal-week-title { text-align: center; font-family: 'JetBrains Mono', monospace; font-size: 0.92rem; font-weight: 600; color: #F4F4F5; padding-top: 6px; }
.cal-week-sub   { text-align: center; font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; color: #71717A; }
.cal-cache-meta { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #71717A; text-align: right; margin-top: 4px; }
</style>
""",
    unsafe_allow_html=True,
)

current_lang = st.session_state.get("lang", "CZ")

t = {
    "CZ": {
        "title": "KALENDÁŘ",
        "desc": "TÝDENNÍ PŘEHLED VÝSLEDKŮ (EARNINGS WHISPERS GRID), MAKRO DAT A SPLITŮ.",
        "reload_btn": "Načíst / Aktualizovat",
        "cache_lbl": "Paměť týdne: {ts} (auto-refresh po 02:00 SEČ)",
        "tab_earn": "Výsledky (Earnings)",
        "tab_macro": "Makro",
        "tab_splits": "Splity",
        "prev_w": "← Předchozí",
        "next_w": "Další →",
        "this_w": "Tento týden",
        "prev_w_lbl": "Minulý týden",
        "next_w_lbl": "Příští týden",
        "today_btn": "Dnes",
        "scope_all": "Všechny firmy",
        "scope_port": "Moje Portfolio",
        "scope_wl": "Můj Watchlist",
        "view_grid": "Mřížka (Whispers)",
        "view_list": "Seznam",
        "bmo": "Before Open",
        "amc": "After Close",
        "search_ph": "Filtrovat ticker, měnu nebo událost...",
        "loading": "NAČÍTÁNÍ OVĚŘENÝCH DAT...",
        "empty_earn": "Pro tento týden a filtr nejsou k dispozici žádné ověřené výsledky.",
        "empty_macro": "Pro tento týden a filtr nejsou k dispozici žádné makro události (zdroj nevrátil data).",
        "empty_splits": "Pro tento týden nejsou hlášeny žádné akciové splity.",
        "imp_all": "Vše",
        "imp_med": "High + Medium",
        "imp_high": "High impact",
        "leg_high": "<b>Červená (High):</b> CPI, úrokové sazby, FOMC/ECB/BoE, NFP, HDP.",
        "leg_med": "<b>Oranžová (Medium):</b> PMI, průmysl, maloobchodní tržby, claims, aukce.",
        "leg_low": "<b>Žlutá (Low):</b> Menší nebo lokální události a projevy.",
        "ai_btn": "AI souhrn týdne (jen ověřená data)",
        "ai_spin": "AI vyhodnocuje týden...",
        "ai_no_key": "Chybí GROQ_API_KEY nebo vybraný model v Nastavení.",
    },
    "EN": {
        "title": "CALENDAR",
        "desc": "WEEKLY EARNINGS WHISPERS GRID, MACRO RELEASES & STOCK SPLITS.",
        "reload_btn": "Load / Refresh",
        "cache_lbl": "Week memory: {ts} (auto-refresh after 02:00 CET)",
        "tab_earn": "Earnings",
        "tab_macro": "Macro",
        "tab_splits": "Splits",
        "prev_w": "← Prev",
        "next_w": "Next →",
        "this_w": "This week",
        "prev_w_lbl": "Last week",
        "next_w_lbl": "Next week",
        "today_btn": "Today",
        "scope_all": "All Companies",
        "scope_port": "My Portfolio",
        "scope_wl": "My Watchlist",
        "view_grid": "Grid (Whispers)",
        "view_list": "List",
        "bmo": "Before Open",
        "amc": "After Close",
        "search_ph": "Filter ticker, currency or event...",
        "loading": "LOADING VERIFIED DATA...",
        "empty_earn": "No verified earnings found for this week and filter.",
        "empty_macro": "No macro events returned for this week and filter.",
        "empty_splits": "No stock splits found for this week.",
        "imp_all": "All",
        "imp_med": "High + Medium",
        "imp_high": "High impact",
        "leg_high": "<b>Red (High):</b> CPI, rates, FOMC/ECB/BoE, NFP, GDP.",
        "leg_med": "<b>Orange (Medium):</b> PMI, manufacturing, retail sales, claims, auctions.",
        "leg_low": "<b>Yellow (Low):</b> Minor or local releases and speeches.",
        "ai_btn": "AI Week Summary (verified data only)",
        "ai_spin": "AI is summarizing the week...",
        "ai_no_key": "Missing GROQ_API_KEY or model in Settings.",
    },
}
_ = t.get(current_lang, t["CZ"])


# --- PERSISTENT NIGHTLY MEMORY ---
def get_nightly_cycle_id() -> str:
    now_prg = datetime.now(ZoneInfo("Europe/Prague"))
    return (now_prg - timedelta(hours=2)).strftime("%Y-%m-%d")


def load_calendar_memory() -> dict:
    if os.path.exists(CALENDAR_CACHE_FILE):
        try:
            with open(CALENDAR_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {"weeks": {}}


def save_calendar_memory(mem_dict: dict, sync_git: bool = False) -> None:
    weeks = mem_dict.get("weeks", {})
    if len(weeks) > 8:
        keys = sorted(weeks.keys(), key=lambda k: weeks[k].get("updated_at", ""), reverse=True)
        mem_dict["weeks"] = {k: weeks[k] for k in keys[:8]}
    with open(CALENDAR_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(mem_dict, f, indent=2, ensure_ascii=False)
    if sync_git:
        try:
            if "GITHUB_TOKEN" in st.secrets:
                token = st.secrets["GITHUB_TOKEN"]
                owner = st.secrets["GITHUB_OWNER"]
                repo = st.secrets["GITHUB_REPO"]
                remote = f"https://{owner}:{token}@github.com/{owner}/{repo}.git"
                subprocess.run(["git", "config", "--global", "user.email", "bot@pokornyterminal.cz"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["git", "config", "--global", "user.name", "Terminal Bot"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["git", "pull", "--rebase", remote, "main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["git", "add", CALENDAR_CACHE_FILE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["git", "commit", "-m", "Kalendar: aktualizace tydenni pameti"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["git", "push", remote, "HEAD:main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def load_watchlist_data() -> dict:
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"portfolio": [], "watchlist": [], "settings": {}}


app_data = load_watchlist_data()
portfolio_tickers = [str(x).upper().strip() for x in app_data.get("portfolio", []) if x]
watchlist_tickers = [str(x).upper().strip() for x in app_data.get("watchlist", []) if x]
all_user_tickers = list(dict.fromkeys(portfolio_tickers + watchlist_tickers))
saved_settings = app_data.get("settings", {})

api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

if "cal_week_offset" not in st.session_state:
    st.session_state.cal_week_offset = 0

c_top_l, c_top_r = st.columns([5.0, 1.4])
c_top_l.title(_["title"])
c_top_l.caption(_["desc"])

# --- HELPERS ---
CZ_WD = ["PONDĚLÍ", "ÚTERÝ", "STŘEDA", "ČTVRTEK", "PÁTEK", "SOBOTA", "NEDĚLE"]
EN_WD = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]
CZ_M = ["", "LED", "ÚNO", "BŘE", "DUB", "KVĚ", "ČVN", "ČVC", "SRP", "ZÁŘ", "ŘÍJ", "LIS", "PRO"]
EN_M = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def fmt_day(d_obj) -> str:
    if current_lang == "CZ":
        return f"{CZ_WD[d_obj.weekday()]}, {d_obj.day}. {CZ_M[d_obj.month]}"
    return f"{EN_WD[d_obj.weekday()]}, {EN_M[d_obj.month]} {d_obj.day}"


def to_float(v):
    if v is None or pd.isna(v):
        return None
    try:
        s = str(v).replace("$", "").replace(",", "").replace("%", "").strip()
        if not s or s in ("N/A", "--", "-", "—"):
            return None
        return float(s)
    except Exception:
        return None


def find_col(df: pd.DataFrame, names: list[str]):
    low_map = {str(c).lower().strip(): c for c in df.columns}
    for n in names:
        if n in low_map:
            return low_map[n]
    for k, orig in low_map.items():
        if any(n in k for n in names):
            return orig
    return None


def detect_session(raw_dt, raw_timing: str = "") -> str:
    t_str = str(raw_timing or "").lower()
    if any(k in t_str for k in ("bmo", "pre", "before")):
        return "BMO"
    if any(k in t_str for k in ("amc", "after")):
        return "AMC"
    try:
        if isinstance(raw_dt, (int, float)) and not isinstance(raw_dt, bool):
            ts = float(raw_dt)
            if ts > 1e11:
                ts /= 1000.0
            dt_ny = datetime.fromtimestamp(ts, tz=ZoneInfo("America/New_York"))
        else:
            dt_p = pd.to_datetime(raw_dt, errors="coerce")
            if pd.isna(dt_p):
                return "AMC"
            dt_ny = dt_p.tz_convert("America/New_York") if getattr(dt_p, "tzinfo", None) else dt_p
        mins = dt_ny.hour * 60 + dt_ny.minute
        return "BMO" if (0 < mins < 9 * 60 + 30) else "AMC"
    except Exception:
        return "AMC"


def extract_date_in_week(val, mon_str: str, sun_str: str):
    if val is None or pd.isna(val):
        return None
    try:
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            ts = float(val)
            if ts > 1e11:
                ts /= 1000.0
            d_iso = datetime.fromtimestamp(ts, tz=ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
        else:
            dt_p = pd.to_datetime(val, errors="coerce")
            if pd.isna(dt_p):
                return None
            if getattr(dt_p, "tzinfo", None) is not None:
                dt_p = dt_p.tz_convert("America/New_York")
            d_iso = dt_p.strftime("%Y-%m-%d")
        return d_iso if (mon_str <= d_iso <= sun_str) else None
    except Exception:
        return None


def nasdaq_headers() -> dict:
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://www.nasdaq.com",
        "Referer": "https://www.nasdaq.com/",
    }


def _is_otc_junk(tkr: str, user_set: set[str]) -> bool:
    if tkr in user_set:
        return False
    if len(tkr) == 5 and tkr.isalpha() and tkr[-1] in ("F", "Y"):
        return True
    return False


# --- STRICT DATA FETCHERS ---
def fetch_earnings_week(mon_str: str, sun_str: str, user_tickers: list[str]) -> list[dict]:
    mon_dt = datetime.strptime(mon_str, "%Y-%m-%d").date()
    days = [(mon_dt + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
    user_set = set(user_tickers or [])
    by_tkr: dict[str, dict] = {}

    # 1. yfinance Calendars (jen nejaktivnější tituly)
    try:
        if hasattr(yf, "Calendars"):
            cal = yf.Calendars(start=mon_str, end=sun_str)
            df = cal.get_earnings_calendar(limit=250, filter_most_active=True)
            if df is not None and not df.empty:
                c_sym = find_col(df, ["symbol", "ticker"])
                c_name = find_col(df, ["companyshortname", "shortname", "longname"])
                c_dt = find_col(df, ["startdatetime", "earningsdate", "date"])
                c_eps_e = find_col(df, ["epsestimate"])
                c_eps_a = find_col(df, ["epsactual"])
                c_mcap = find_col(df, ["marketcap"])
                c_tim = find_col(df, ["timing", "earningsdatetime"])
                for idx_r, row in df.iterrows():
                    raw_dt = row[c_dt] if c_dt else idx_r
                    d_iso = extract_date_in_week(raw_dt, mon_str, sun_str)
                    if not d_iso:
                        continue
                    tkr = str(row[c_sym] if c_sym else idx_r).strip().upper()
                    if not re.fullmatch(r"[A-Z0-9.\-]{1,8}", tkr) or _is_otc_junk(tkr, user_set):
                        continue
                    by_tkr[tkr] = {
                        "date": d_iso,
                        "ticker": tkr,
                        "name": str(row[c_name]).strip() if (c_name and pd.notna(row[c_name])) else tkr,
                        "session": detect_session(raw_dt, row[c_tim] if c_tim else ""),
                        "eps_act": to_float(row[c_eps_a]) if c_eps_a else None,
                        "eps_est": to_float(row[c_eps_e]) if c_eps_e else None,
                        "market_cap": to_float(row[c_mcap]) if c_mcap else 0.0,
                    }
    except Exception:
        pass

    # 2. Nasdaq Earnings API
    def _one_nasdaq_day(d_s: str) -> list[dict]:
        res = []
        try:
            r = requests.get(
                f"https://api.nasdaq.com/api/calendar/earnings?date={d_s}",
                headers=nasdaq_headers(),
                timeout=7,
            )
            if r.status_code == 200:
                rows = (r.json().get("data") or {}).get("rows") or []
                for row in rows:
                    tkr = str(row.get("symbol") or "").strip().upper()
                    if not re.fullmatch(r"[A-Z0-9.\-]{1,8}", tkr) or _is_otc_junk(tkr, user_set):
                        continue
                    res.append(
                        {
                            "date": d_s,
                            "ticker": tkr,
                            "name": str(row.get("name") or tkr).strip(),
                            "session": detect_session(d_s, row.get("time") or ""),
                            "eps_act": to_float(row.get("eps")),
                            "eps_est": to_float(row.get("epsForecast")),
                            "market_cap": to_float(row.get("marketCap")) or 0.0,
                        }
                    )
        except Exception:
            pass
        return res

    with ThreadPoolExecutor(max_workers=7) as ex:
        for fut in as_completed([ex.submit(_one_nasdaq_day, d) for d in days]):
            for item in fut.result():
                tkr = item["ticker"]
                if tkr not in by_tkr:
                    by_tkr[tkr] = item

    # 3. User Portfolio & Watchlist (nejvyšší priorita)
    def _one_user_tkr(tkr: str) -> list[dict]:
        out = []
        try:
            ed = yf.Ticker(tkr).get_earnings_dates(limit=6)
            if ed is not None and not ed.empty:
                idx = ed.index.tz_convert("America/New_York").tz_localize(None) if ed.index.tz else ed.index
                ed.index = idx
                for dt_i, r_i in ed.iterrows():
                    d_s = dt_i.strftime("%Y-%m-%d")
                    if mon_str <= d_s <= sun_str:
                        out.append(
                            {
                                "date": d_s,
                                "ticker": tkr,
                                "name": tkr,
                                "session": detect_session(dt_i, ""),
                                "eps_act": to_float(r_i.get("Reported EPS")),
                                "eps_est": to_float(r_i.get("EPS Estimate")),
                                "market_cap": 1e13,
                            }
                        )
        except Exception:
            pass
        return out

    if user_tickers:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for fut in as_completed([ex.submit(_one_user_tkr, tk) for tk in user_tickers]):
                for item in fut.result():
                    by_tkr[item["ticker"]] = item

    items = list(by_tkr.values())
    items.sort(key=lambda x: (x["date"], -(x.get("market_cap") or 0.0), x["ticker"]))
    return items


def fetch_macro_week(mon_str: str, sun_str: str) -> list[dict]:
    events = []
    urls = [
        "https://nfs.faireconomy.media/ff_calendar_thisweek.xml",
        "https://nfs.faireconomy.media/ff_calendar_nextweek.xml",
    ]
    for u in urls:
        try:
            r = requests.get(u, headers={"User-Agent": random.choice(USER_AGENTS)}, timeout=7)
            if r.status_code != 200:
                continue
            root = ET.fromstring(r.content)
            for ev in root.findall(".//event"):
                title = (ev.findtext("title") or "").strip()
                if not title:
                    continue
                dt_p = pd.to_datetime((ev.findtext("date") or "").strip(), errors="coerce")
                if pd.isna(dt_p):
                    continue
                d_iso = dt_p.strftime("%Y-%m-%d")
                if not (mon_str <= d_iso <= sun_str):
                    continue
                imp_raw = (ev.findtext("impact") or "").strip().lower()
                imp = "HIGH" if "high" in imp_raw else ("MEDIUM" if "medium" in imp_raw else "LOW")
                act = (ev.findtext("actual") or "").strip()
                fcst = (ev.findtext("forecast") or "").strip()
                prev = (ev.findtext("previous") or "").strip()
                events.append(
                    {
                        "date": d_iso,
                        "time": (ev.findtext("time") or "").strip(),
                        "ccy": (ev.findtext("country") or "").strip().upper(),
                        "event": title,
                        "impact": imp,
                        "actual": "" if act in ("", "N/A", "-") else act,
                        "forecast": "" if fcst in ("", "N/A", "-") else fcst,
                        "previous": "" if prev in ("", "N/A", "-") else prev,
                    }
                )
        except Exception:
            pass

    seen = set()
    uniq = []
    for e in events:
        k = (e["date"], e["time"], e["ccy"], e["event"])
        if k not in seen:
            seen.add(k)
            uniq.append(e)
    return uniq


def fetch_splits_week(mon_str: str, sun_str: str) -> list[dict]:
    out = []
    try:
        r = requests.get(
            "https://api.nasdaq.com/api/calendar/splits",
            headers=nasdaq_headers(),
            timeout=7,
        )
        if r.status_code == 200:
            rows = (r.json().get("data") or {}).get("rows") or []
            for row in rows:
                d_iso = extract_date_in_week(row.get("executionDate") or row.get("payableDate"), mon_str, sun_str)
                if not d_iso:
                    continue
                out.append(
                    {
                        "date": d_iso,
                        "ticker": str(row.get("symbol") or "").strip().upper(),
                        "name": str(row.get("name") or "").strip(),
                        "ratio": str(row.get("ratio") or "—").strip(),
                    }
                )
    except Exception:
        pass
    out.sort(key=lambda x: (x["date"], x["ticker"]))
    return out


def get_week_bundle(mon_str: str, sun_str: str, user_tickers: list[str], force_refresh: bool = False) -> dict:
    week_key = f"{mon_str}_{sun_str}"
    cycle_id = get_nightly_cycle_id()
    mem = load_calendar_memory()
    cached = mem.get("weeks", {}).get(week_key)

    if not force_refresh and cached and cached.get("cycle_id") == cycle_id:
        return cached

    with ThreadPoolExecutor(max_workers=3) as ex:
        fe = ex.submit(fetch_earnings_week, mon_str, sun_str, user_tickers)
        fm = ex.submit(fetch_macro_week, mon_str, sun_str)
        fs = ex.submit(fetch_splits_week, mon_str, sun_str)
        bundle = {
            "cycle_id": cycle_id,
            "updated_at": datetime.now(ZoneInfo("Europe/Prague")).strftime("%d.%m.%Y %H:%M"),
            "earnings": fe.result(),
            "macro": fm.result(),
            "splits": fs.result(),
        }
    mem.setdefault("weeks", {})[week_key] = bundle
    save_calendar_memory(mem, sync_git=force_refresh)
    return bundle


def call_llm_simple(prompt_txt: str):
    if not api_key or not selected_model:
        return None
    url = (
        "https://api.groq.com/openai/v1/chat/completions"
        if model_provider == "Groq"
        else "https://api.openai.com/v1/chat/completions"
    )
    payload = json.dumps(
        {
            "model": selected_model,
            "messages": [{"role": "user", "content": prompt_txt}],
            "temperature": 0.15,
            "max_tokens": 800,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": random.choice(USER_AGENTS),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]


force_reload = False
with c_top_r:
    st.markdown('<div style="padding-top:20px;"></div>', unsafe_allow_html=True)
    if st.button(_["reload_btn"], use_container_width=True, type="primary"):
        force_reload = True

# --- WEEK NAVIGATION ---
today_prg = datetime.now(ZoneInfo("Europe/Prague")).date()
curr_mon = today_prg - timedelta(days=today_prg.weekday())
sel_mon = curr_mon + timedelta(weeks=st.session_state.cal_week_offset)
sel_sun = sel_mon + timedelta(days=6)
mon_str = sel_mon.strftime("%Y-%m-%d")
sun_str = sel_sun.strftime("%Y-%m-%d")

if st.session_state.cal_week_offset == 0:
    week_title = _["this_w"]
elif st.session_state.cal_week_offset == -1:
    week_title = _["prev_w_lbl"]
elif st.session_state.cal_week_offset == 1:
    week_title = _["next_w_lbl"]
else:
    week_title = f"{sel_mon.day}.{sel_mon.month}. – {sel_sun.day}.{sel_sun.month}.{sel_sun.year}"

n1, n2, n3, n4 = st.columns([1.2, 2.4, 1.2, 0.8])
with n1:
    if st.button(_["prev_w"], use_container_width=True):
        st.session_state.cal_week_offset -= 1
        st.rerun()
with n2:
    st.markdown(
        f'<div class="cal-week-title">{week_title}</div>'
        f'<div class="cal-week-sub">{sel_mon.strftime("%d.%m.%Y")} – {sel_sun.strftime("%d.%m.%Y")}</div>',
        unsafe_allow_html=True,
    )
with n3:
    if st.button(_["next_w"], use_container_width=True):
        st.session_state.cal_week_offset += 1
        st.rerun()
with n4:
    if st.session_state.cal_week_offset != 0 and st.button(_["today_btn"], use_container_width=True):
        st.session_state.cal_week_offset = 0
        st.rerun()

with st.spinner(_["loading"]):
    week_data = get_week_bundle(mon_str, sun_str, all_user_tickers, force_refresh=force_reload)

st.markdown(
    f'<div class="cal-cache-meta">{_["cache_lbl"].format(ts=week_data.get("updated_at", ""))}</div>',
    unsafe_allow_html=True,
)
st.markdown("---")

# --- TABS (NO IPO) ---
tab_earn, tab_macro, tab_splits = st.tabs([_["tab_earn"], _["tab_macro"], _["tab_splits"]])

# --- TAB 1: EARNINGS ---
with tab_earn:
    fc1, fc2, fc3 = st.columns([1.8, 1.2, 1.5])
    scope = fc1.radio(
        "SCOPE",
        [_["scope_all"], _["scope_port"], _["scope_wl"]],
        horizontal=True,
        label_visibility="collapsed",
    )
    view_mode = fc2.radio(
        "VIEW",
        [_["view_grid"], _["view_list"]],
        horizontal=True,
        label_visibility="collapsed",
    )
    q_e = fc3.text_input("QE", placeholder=_["search_ph"], label_visibility="collapsed").strip().lower()

    earn_rows = []
    for it in week_data.get("earnings", []):
        tk = it["ticker"]
        if scope == _["scope_port"] and tk not in portfolio_tickers:
            continue
        if scope == _["scope_wl"] and tk not in watchlist_tickers:
            continue
        if q_e and q_e not in tk.lower() and q_e not in it["name"].lower():
            continue
        earn_rows.append(it)

    if not earn_rows:
        st.info(_["empty_earn"])
    elif view_mode == _["view_grid"]:
        cols_html = ['<div class="ew-board">']
        for d_off in range(5):
            d_obj = sel_mon + timedelta(days=d_off)
            d_iso = d_obj.strftime("%Y-%m-%d")
            day_items = [x for x in earn_rows if x["date"] == d_iso]
            bmo_items = [x for x in day_items if x.get("session") == "BMO"][:10]
            amc_items = [x for x in day_items if x.get("session") != "BMO"][:10]

            def _cards_html(lst: list[dict]) -> str:
                out_h = []
                for x in lst:
                    tk = x["ticker"]
                    is_wl = "ew-card-wl" if (tk in portfolio_tickers or tk in watchlist_tickers) else ""
                    logo = f"https://assets.parqet.com/logos/symbol/{tk}?format=png"
                    eps_txt = ""
                    if x.get("eps_act") is not None:
                        eps_txt = f'EPS {x["eps_act"]:.2f}'
                    elif x.get("eps_est") is not None:
                        eps_txt = f'Est {x["eps_est"]:.2f}'
                    out_h.append(
                        f'<div class="ew-card {is_wl}">'
                        f'<img class="ew-logo" src="{logo}" onerror="this.style.display=\'none\';" />'
                        f'<div class="ew-tkr">{tk}</div>'
                        f'<div class="ew-nm">{x["name"]}</div>'
                        f'{f"<div class=\'ew-eps\'>{eps_txt}</div>" if eps_txt else ""}'
                        f"</div>"
                    )
                return "".join(out_h)

            cols_html.append(
                f'<div class="ew-day-col">'
                f'<div class="ew-day-title">{fmt_day(d_obj)}</div>'
                f'<div class="ew-sessions">'
                f'<div class="ew-sess"><div class="ew-sess-lbl">{_["bmo"]}</div>{_cards_html(bmo_items)}</div>'
                f'<div class="ew-sess"><div class="ew-sess-lbl">{_["amc"]}</div>{_cards_html(amc_items)}</div>'
                f"</div></div>"
            )
        cols_html.append("</div>")
        st.markdown("".join(cols_html), unsafe_allow_html=True)
    else:
        by_d: dict[str, list[dict]] = {}
        for x in earn_rows:
            by_d.setdefault(x["date"], []).append(x)
        for d_iso in sorted(by_d.keys()):
            d_obj = datetime.strptime(d_iso, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{fmt_day(d_obj)}</div>', unsafe_allow_html=True)
            rows = ['<div class="cal-group-box">']
            for x in by_d[d_iso]:
                tk = x["ticker"]
                sess_lbl = _["bmo"] if x.get("session") == "BMO" else _["amc"]
                s_cls = "cal-badge-bmo" if x.get("session") == "BMO" else "cal-badge-amc"
                eps_s = (
                    f'EPS {x["eps_act"]:.2f}'
                    if x.get("eps_act") is not None
                    else (f'Est {x["eps_est"]:.2f}' if x.get("eps_est") is not None else "")
                )
                rows.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><span class="cal-ticker">{tk}</span><span class="cal-name">{x["name"]}</span><span class="cal-badge {s_cls}">{sess_lbl}</span></div>'
                    f'<div class="cal-right"><span>{eps_s}</span></div></div>'
                )
            rows.append("</div>")
            st.markdown("".join(rows), unsafe_allow_html=True)

# --- TAB 2: MACRO ---
with tab_macro:
    st.markdown(
        f'<div class="cal-legend-box">'
        f'<div class="cal-legend-item"><span class="cal-dot-high"></span><span>{_["leg_high"]}</span></div>'
        f'<div class="cal-legend-item"><span class="cal-dot-med"></span><span>{_["leg_med"]}</span></div>'
        f'<div class="cal-legend-item"><span class="cal-dot-low"></span><span>{_["leg_low"]}</span></div>'
        f"</div>",
        unsafe_allow_html=True,
    )
    mc1, mc2 = st.columns([2.2, 1.6])
    imp_f = mc1.radio(
        "IMP",
        [_["imp_all"], _["imp_med"], _["imp_high"]],
        horizontal=True,
        label_visibility="collapsed",
    )
    q_m = mc2.text_input("QM", placeholder=_["search_ph"], label_visibility="collapsed").strip().lower()

    mac_rows = []
    for ev in week_data.get("macro", []):
        imp = ev.get("impact", "LOW")
        if imp_f == _["imp_high"] and imp != "HIGH":
            continue
        if imp_f == _["imp_med"] and imp not in ("HIGH", "MEDIUM"):
            continue
        if q_m and q_m not in ev["event"].lower() and q_m not in ev.get("ccy", "").lower():
            continue
        mac_rows.append(ev)

    if not mac_rows:
        st.info(_["empty_macro"])
    else:
        by_d: dict[str, list[dict]] = {}
        for ev in mac_rows:
            by_d.setdefault(ev["date"], []).append(ev)
        for d_iso in sorted(by_d.keys()):
            d_obj = datetime.strptime(d_iso, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{fmt_day(d_obj)}</div>', unsafe_allow_html=True)
            rows = ['<div class="cal-group-box">']
            for ev in by_d[d_iso]:
                dot = (
                    "cal-dot-high"
                    if ev["impact"] == "HIGH"
                    else ("cal-dot-med" if ev["impact"] == "MEDIUM" else "cal-dot-low")
                )
                fcst = f'Fcst {ev["forecast"]}' if ev.get("forecast") else ""
                prev = f'Prev {ev["previous"]}' if ev.get("previous") else ""
                rows.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><span class="{dot}"></span><span class="cal-ccy">{ev.get("ccy","")}</span><span class="cal-name">{ev["event"]}</span></div>'
                    f'<div class="cal-right"><span class="cal-mac-time">{ev.get("time","")}</span><span class="cal-mac-act">{ev.get("actual","")}</span><span class="cal-mac-fcst">{fcst}</span><span class="cal-mac-prev">{prev}</span></div>'
                    f"</div>"
                )
            rows.append("</div>")
            st.markdown("".join(rows), unsafe_allow_html=True)

# --- TAB 3: SPLITS ---
with tab_splits:
    sp_rows = week_data.get("splits", [])
    if not sp_rows:
        st.info(_["empty_splits"])
    else:
        by_d: dict[str, list[dict]] = {}
        for sp in sp_rows:
            by_d.setdefault(sp["date"], []).append(sp)
        for d_iso in sorted(by_d.keys()):
            d_obj = datetime.strptime(d_iso, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{fmt_day(d_obj)}</div>', unsafe_allow_html=True)
            rows = ['<div class="cal-group-box">']
            for sp in by_d[d_iso]:
                rows.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><div class="cal-logo-fallback">{sp["ticker"][:3]}</div><span class="cal-ticker">{sp["ticker"]}</span><span class="cal-name">{sp["name"]}</span></div>'
                    f'<div class="cal-right"><span>{sp["ratio"]}</span></div></div>'
                )
            rows.append("</div>")
            st.markdown("".join(rows), unsafe_allow_html=True)

# --- AI SUMMARY ---
st.markdown("---")
if st.button(_["ai_btn"], use_container_width=True):
    if not api_key or not selected_model:
        st.warning(_["ai_no_key"])
    else:
        with st.spinner(_["ai_spin"]):
            ctx = json.dumps(
                {
                    "week": f"{mon_str}..{sun_str}",
                    "earnings_watchlist": [
                        e for e in week_data.get("earnings", []) if e["ticker"] in all_user_tickers
                    ],
                    "earnings_top": week_data.get("earnings", [])[:20],
                    "macro_high": [m for m in week_data.get("macro", []) if m["impact"] == "HIGH"][:20],
                },
                ensure_ascii=False,
            )
            prompt = f"Shrň POUZE ověřená data z JSONu pro týden {mon_str}..{sun_str}. Nic si nevymýšlej.\n{ctx}"
            try:
                res = call_llm_simple(prompt)
                if res:
                    with st.container(border=True):
                        st.markdown(res)
            except Exception as e:
                st.error(f"AI Error: {e}")