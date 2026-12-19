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

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

/* Earnings 5-day grid */
.cal-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    background-color: #0D0F12;
    border: 1px solid #232730;
    border-radius: 8px;
    overflow: hidden;
    margin: 12px 0 18px 0;
}
@media (max-width: 1150px) {
    .cal-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 680px) {
    .cal-grid { grid-template-columns: 1fr; }
}
.cal-col {
    border-right: 1px solid #1D2129;
    min-height: 280px;
    display: flex;
    flex-direction: column;
}
.cal-col:last-child { border-right: none; }
.cal-col-hdr {
    text-align: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    font-weight: 700;
    color: #F4F4F5;
    background-color: #13161C;
    border-bottom: 1px solid #1D2129;
    padding: 8px 6px;
}
.cal-slots {
    display: grid;
    grid-template-columns: 1fr 1fr;
    flex: 1;
}
.cal-slot {
    padding: 8px 6px;
    border-right: 1px dashed #1D2129;
}
.cal-slot:last-child { border-right: none; }
.cal-slot-lbl {
    text-align: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.64rem;
    color: #71717A;
    text-transform: uppercase;
    margin-bottom: 8px;
}
.cal-tile {
    background-color: #12151B;
    border: 1px solid #222630;
    border-radius: 6px;
    padding: 7px 5px;
    margin-bottom: 6px;
    text-align: center;
}
.cal-tile-hi {
    border-color: rgba(251, 191, 36, 0.55);
    background-color: rgba(251, 191, 36, 0.06);
}
.cal-tile-logo {
    width: 24px;
    height: 24px;
    object-fit: contain;
    border-radius: 4px;
    background: #181B20;
    margin: 0 auto 4px auto;
    display: block;
}
.cal-tile-tkr {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    font-weight: 700;
    color: #60A5FA;
    line-height: 1.15;
}
.cal-tile-name {
    font-size: 0.64rem;
    color: #A1A1AA;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.cal-tile-eps {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.62rem;
    color: #E4E4E7;
    margin-top: 2px;
}

/* Macro table */
.mac-table-wrap {
    background-color: #0D0F12;
    border: 1px solid #232730;
    border-radius: 8px;
    overflow-x: auto;
    margin: 10px 0 18px 0;
}
.mac-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.84rem;
}
.mac-table th {
    background-color: #141820;
    color: #A1A1AA;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 9px 12px;
    border-bottom: 1px solid #232730;
    text-align: left;
    white-space: nowrap;
}
.mac-table th.num, .mac-table td.num { text-align: right; font-family: 'JetBrains Mono', monospace; }
.mac-table td {
    padding: 8px 12px;
    border-bottom: 1px solid #181C24;
    color: #E4E4E7;
    vertical-align: middle;
}
.mac-table tr:hover td { background-color: #13171F; }
.mac-date-cell {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    color: #71717A;
    white-space: nowrap;
}
.mac-ccy {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 700;
    color: #D4D4D8;
    background: #181C24;
    border: 1px solid #272D38;
    border-radius: 4px;
    padding: 1px 6px;
    display: inline-block;
}
.imp-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    display: inline-block;
}
.imp-high { background: #EF4444; }
.imp-med  { background: #F59E0B; }
.imp-low  { background: #EAB308; }

/* Generic list & header */
.cal-day-hdr {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 18px 0 8px 0;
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
.cal-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
.cal-ticker { font-family: 'JetBrains Mono', monospace; font-size: 0.86rem; font-weight: 700; color: #60A5FA; min-width: 64px; }
.cal-name { font-size: 0.86rem; color: #D4D4D8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cal-right { font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; color: #F4F4F5; }
.cal-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    padding: 2px 7px;
    border-radius: 4px;
    background: #181B20;
    border: 1px solid #272A30;
    color: #A1A1AA;
}
.cal-badge-bmo { color: #38BDF8; border-color: rgba(56,189,248,0.35); background: rgba(56,189,248,0.10); }
.cal-badge-amc { color: #C084FC; border-color: rgba(192,132,252,0.35); background: rgba(192,132,252,0.10); }
.cal-legend {
    background-color: #0D0F12;
    border: 1px solid #1F2227;
    border-radius: 8px;
    padding: 10px 14px;
    margin: 10px 0 12px 0;
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    font-size: 0.80rem;
    color: #A1A1AA;
}
.cal-legend > div { display: flex; align-items: center; gap: 7px; }
.cal-week-title { text-align: center; font-family: 'JetBrains Mono', monospace; font-size: 0.92rem; font-weight: 600; color: #F4F4F5; padding-top: 6px; }
.cal-week-sub   { text-align: center; font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; color: #71717A; }
.cal-cache-meta { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #71717A; text-align: right; margin-top: 4px; }
</style>
""",
    unsafe_allow_html=True,
)

current_lang = st.session_state.get("lang", "CZ")

TEXTS = {
    "CZ": {
        "title": "KALENDÁŘ",
        "desc": "Týdenní přehled výsledků v mřížce dnů, makroekonomická tabulka a akciové splity.",
        "reload": "Načíst / Aktualizovat",
        "cache": "Paměť týdne: {ts} (auto-obnova po 02:00 SEČ)",
        "tab_earn": "Výsledky",
        "tab_macro": "Makro",
        "tab_splits": "Splity",
        "prev": "← Předchozí",
        "next": "Další →",
        "this_w": "Tento týden",
        "prev_w": "Minulý týden",
        "next_w": "Příští týden",
        "today": "Dnes",
        "all": "Vše",
        "port": "Moje Portfolio",
        "wl": "Můj Watchlist",
        "grid": "Mřížka",
        "list": "Seznam",
        "bmo": "Before Open",
        "amc": "After Close",
        "search": "Filtrovat ticker, měnu nebo událost...",
        "loading": "Načítání ověřených kalendářových dat...",
        "empty_e": "Pro zvolený týden a filtr nejsou k dispozici žádné výsledky.",
        "empty_m": "Pro zvolený týden a filtr nejsou k dispozici žádné makro události.",
        "empty_s": "Pro zvolený týden nejsou hlášeny žádné splity.",
        "imp_all": "Vše",
        "imp_hm": "Vysoký + Střední",
        "imp_h": "Vysoký dopad",
        "col_date": "Datum",
        "col_time": "Čas",
        "col_ccy": "Měna",
        "col_imp": "Dopad",
        "col_event": "Událost",
        "col_act": "Skutečnost",
        "col_fcst": "Očekávání",
        "col_prev": "Předchozí",
        "leg_h": "<b>Červená:</b> Hlavní katalyzátory (CPI, sazby, centrální banky, NFP, HDP).",
        "leg_m": "<b>Oranžová:</b> Střední dopad (PMI, průmysl, maloobchod, claims, aukce).",
        "leg_l": "<b>Žlutá:</b> Menší nebo lokální události a projevy.",
        "ai_btn": "AI souhrn týdne (jen ověřená data)",
        "ai_spin": "AI vyhodnocuje týden...",
        "ai_missing": "Chybí GROQ_API_KEY nebo vybraný model v Nastavení.",
    },
    "EN": {
        "title": "CALENDAR",
        "desc": "Weekly earnings grid, macroeconomic table, and stock splits.",
        "reload": "Load / Refresh",
        "cache": "Week memory: {ts} (auto-refresh after 02:00 CET)",
        "tab_earn": "Earnings",
        "tab_macro": "Macro",
        "tab_splits": "Splits",
        "prev": "← Prev",
        "next": "Next →",
        "this_w": "This week",
        "prev_w": "Last week",
        "next_w": "Next week",
        "today": "Today",
        "all": "All",
        "port": "My Portfolio",
        "wl": "My Watchlist",
        "grid": "Grid",
        "list": "List",
        "bmo": "Before Open",
        "amc": "After Close",
        "search": "Filter ticker, currency, or event...",
        "loading": "Loading verified calendar data...",
        "empty_e": "No earnings releases found for this week and filter.",
        "empty_m": "No macro events found for this week and filter.",
        "empty_s": "No stock splits found for this week.",
        "imp_all": "All",
        "imp_hm": "High + Medium",
        "imp_h": "High impact",
        "col_date": "Date",
        "col_time": "Time",
        "col_ccy": "Currency",
        "col_imp": "Impact",
        "col_event": "Event",
        "col_act": "Actual",
        "col_fcst": "Forecast",
        "col_prev": "Previous",
        "leg_h": "<b>Red:</b> Major catalysts (CPI, rates, central banks, NFP, GDP).",
        "leg_m": "<b>Orange:</b> Moderate impact (PMI, manufacturing, retail sales, claims, auctions).",
        "leg_l": "<b>Yellow:</b> Minor or local releases and speeches.",
        "ai_btn": "AI Weekly Summary (verified data only)",
        "ai_spin": "AI is summarizing the week...",
        "ai_missing": "Missing GROQ_API_KEY or selected model in Settings.",
    },
}
T = TEXTS.get(current_lang, TEXTS["CZ"])


def get_nasdaq_headers() -> dict:
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://www.nasdaq.com",
        "Referer": "https://www.nasdaq.com/",
    }


# --- MEMORY & CONFIG ---
def get_cycle_id() -> str:
    now_prg = datetime.now(ZoneInfo("Europe/Prague"))
    return (now_prg - timedelta(hours=2)).strftime("%Y-%m-%d")


def load_memory() -> dict:
    if os.path.exists(CALENDAR_CACHE_FILE):
        try:
            with open(CALENDAR_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {"weeks": {}}


def save_memory(mem: dict, sync_git: bool = False) -> None:
    weeks = mem.get("weeks", {})
    if len(weeks) > 8:
        keys = sorted(weeks.keys(), key=lambda k: weeks[k].get("updated_at", ""), reverse=True)
        mem["weeks"] = {k: weeks[k] for k in keys[:8]}
    with open(CALENDAR_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(mem, f, indent=2, ensure_ascii=False)
    if sync_git:
        try:
            if "GITHUB_TOKEN" in st.secrets:
                token = st.secrets["GITHUB_TOKEN"]
                owner = st.secrets["GITHUB_OWNER"]
                repo = st.secrets["GITHUB_REPO"]
                remote = f"https://{owner}:{token}@github.com/{owner}/{repo}.git"
                for cmd in (
                    ["git", "config", "--global", "user.email", "bot@pokornyterminal.cz"],
                    ["git", "config", "--global", "user.name", "Terminal Bot"],
                    ["git", "pull", "--rebase", remote, "main"],
                    ["git", "add", CALENDAR_CACHE_FILE],
                    ["git", "commit", "-m", "Kalendar: aktualizace tydenni pameti"],
                    ["git", "push", remote, "HEAD:main"],
                ):
                    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def load_watchlist() -> dict:
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"portfolio": [], "watchlist": [], "settings": {}}


app_data = load_watchlist()
portfolio_tickers = [str(x).upper().strip() for x in app_data.get("portfolio", []) if x]
watchlist_tickers = [str(x).upper().strip() for x in app_data.get("watchlist", []) if x]
all_user_tickers = list(dict.fromkeys(portfolio_tickers + watchlist_tickers))
saved_settings = app_data.get("settings", {})

api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

today_prg = datetime.now(ZoneInfo("Europe/Prague")).date()
if "cal_week_offset" not in st.session_state:
    # O víkendu (So/Ne) rovnou otevřeme nadcházející obchodní týden
    st.session_state.cal_week_offset = 1 if today_prg.weekday() >= 5 else 0

c_hdr_l, c_hdr_r = st.columns([5.0, 1.4])
c_hdr_l.title(T["title"])
c_hdr_l.caption(T["desc"])

# --- DATE & PARSING HELPERS ---
CZ_WD = ["Po", "Út", "St", "Čt", "Pá", "So", "Ne"]
EN_WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
CZ_M = ["", "Led", "Úno", "Bře", "Dub", "Kvě", "Čvn", "Čvc", "Srp", "Zář", "Říj", "Lis", "Pro"]
EN_M = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_day_short(d_obj) -> str:
    if current_lang == "CZ":
        return f"{CZ_WD[d_obj.weekday()]} {d_obj.day}. {CZ_M[d_obj.month]}"
    return f"{EN_WD[d_obj.weekday()]} {EN_M[d_obj.month]} {d_obj.day}"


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


def is_otc_junk(tkr: str, user_set: set[str]) -> bool:
    if tkr in user_set:
        return False
    if "." in tkr:
        return True
    if len(tkr) == 5 and tkr.isalpha() and tkr[-1] in ("F", "Y"):
        return True
    return False


# --- FETCHERS ---
def fetch_earnings(mon_str: str, sun_str: str, user_tickers: list[str]) -> list[dict]:
    mon_dt = datetime.strptime(mon_str, "%Y-%m-%d").date()
    days = [(mon_dt + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
    user_set = set(user_tickers or [])
    today_ny_iso = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    by_tkr: dict[str, dict] = {}

    # 1. yfinance Calendars
    try:
        if hasattr(yf, "Calendars"):
            cal = yf.Calendars(start=mon_str, end=sun_str)
            df = cal.get_earnings_calendar(limit=500, filter_most_active=False)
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
                    if not re.fullmatch(r"[A-Z0-9.\-]{1,8}", tkr) or is_otc_junk(tkr, user_set):
                        continue
                    eps_a_val = to_float(row[c_eps_a]) if c_eps_a else None
                    # Vyřadit podezřelé budoucí záznamy, které už mají vypsané Reported EPS
                    if d_iso > today_ny_iso and eps_a_val is not None:
                        continue
                    by_tkr[tkr] = {
                        "date": d_iso,
                        "ticker": tkr,
                        "name": str(row[c_name]).strip() if (c_name and pd.notna(row[c_name])) else tkr,
                        "session": detect_session(raw_dt, row[c_tim] if c_tim else ""),
                        "eps_act": eps_a_val,
                        "eps_est": to_float(row[c_eps_e]) if c_eps_e else None,
                        "market_cap": to_float(row[c_mcap]) if c_mcap else 0.0,
                    }
    except Exception:
        pass

    # 2. Nasdaq API doplnění
    def _nasdaq_day(d_s: str) -> list[dict]:
        rows_out = []
        try:
            r = requests.get(
                f"https://api.nasdaq.com/api/calendar/earnings?date={d_s}",
                headers=get_nasdaq_headers(),
                timeout=7,
            )
            if r.status_code == 200:
                rows = (r.json().get("data") or {}).get("rows") or []
                for row in rows:
                    tkr = str(row.get("symbol") or "").strip().upper()
                    if not re.fullmatch(r"[A-Z0-9.\-]{1,8}", tkr) or is_otc_junk(tkr, user_set):
                        continue
                    eps_a_val = to_float(row.get("eps"))
                    if d_s > today_ny_iso and eps_a_val is not None:
                        continue
                    rows_out.append(
                        {
                            "date": d_s,
                            "ticker": tkr,
                            "name": str(row.get("name") or tkr).strip(),
                            "session": detect_session(d_s, row.get("time") or ""),
                            "eps_act": eps_a_val,
                            "eps_est": to_float(row.get("epsForecast")),
                            "market_cap": to_float(row.get("marketCap")) or 0.0,
                        }
                    )
        except Exception:
            pass
        return rows_out

    with ThreadPoolExecutor(max_workers=7) as ex:
        for fut in as_completed([ex.submit(_nasdaq_day, d) for d in days]):
            for item in fut.result():
                by_tkr.setdefault(item["ticker"], item)

    # 3. Portfolio & Watchlist (nejvyšší priorita)
    def _user_tkr(tkr: str) -> list[dict]:
        out = []
        try:
            tk = yf.Ticker(tkr)
            ed = tk.get_earnings_dates(limit=6)
            if ed is not None and not ed.empty:
                idx = ed.index.tz_convert("America/New_York").tz_localize(None) if ed.index.tz else ed.index
                ed.index = idx
                comp_name = tkr
                try:
                    inf = tk.info
                    comp_name = (inf.get("shortName") or inf.get("longName") or tkr).strip()
                except Exception:
                    pass
                for dt_i, r_i in ed.iterrows():
                    d_s = dt_i.strftime("%Y-%m-%d")
                    if mon_str <= d_s <= sun_str:
                        eps_a_val = to_float(r_i.get("Reported EPS"))
                        if d_s > today_ny_iso and eps_a_val is not None:
                            eps_a_val = None
                        out.append(
                            {
                                "date": d_s,
                                "ticker": tkr,
                                "name": comp_name,
                                "session": detect_session(dt_i, ""),
                                "eps_act": eps_a_val,
                                "eps_est": to_float(r_i.get("EPS Estimate")),
                                "market_cap": 1e13,
                            }
                        )
        except Exception:
            pass
        return out

    if user_tickers:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for fut in as_completed([ex.submit(_user_tkr, tk) for tk in user_tickers]):
                for item in fut.result():
                    by_tkr[item["ticker"]] = item

    items = list(by_tkr.values())
    items.sort(key=lambda x: (x["date"], -(x.get("market_cap") or 0.0), x["ticker"]))
    return items


def fetch_macro(mon_str: str, sun_str: str) -> list[dict]:
    mon_dt = datetime.strptime(mon_str, "%Y-%m-%d").date()
    days = [(mon_dt + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
    events: list[dict] = []

    # 1. JSON ekonomický feed
    json_urls = [
        "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
        "https://nfs.faireconomy.media/ff_calendar_nextweek.json",
    ]
    for u in json_urls:
        try:
            r = requests.get(u, headers={"User-Agent": random.choice(USER_AGENTS)}, timeout=8)
            if r.status_code != 200:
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
                dt_prg = dt_p.tz_convert("Europe/Prague")
                d_iso = dt_prg.strftime("%Y-%m-%d")
                if not (mon_str <= d_iso <= sun_str):
                    continue
                imp_raw = str(ev.get("impact") or "").strip().lower()
                imp = "HIGH" if "high" in imp_raw else ("MEDIUM" if "medium" in imp_raw else "LOW")
                act = str(ev.get("actual") or "").strip()
                fcst = str(ev.get("forecast") or "").strip()
                prev = str(ev.get("previous") or "").strip()
                events.append(
                    {
                        "date": d_iso,
                        "time": dt_prg.strftime("%H:%M"),
                        "ccy": str(ev.get("country") or "").strip().upper(),
                        "impact": imp,
                        "event": title,
                        "actual": "" if act in ("", "N/A", "-") else act,
                        "forecast": "" if fcst in ("", "N/A", "-") else fcst,
                        "previous": "" if prev in ("", "N/A", "-") else prev,
                    }
                )
        except Exception:
            pass

    # 2. Záloha: XML ekonomický feed
    if not events:
        xml_urls = [
            "https://nfs.faireconomy.media/ff_calendar_thisweek.xml",
            "https://nfs.faireconomy.media/ff_calendar_nextweek.xml",
        ]
        for u in xml_urls:
            try:
                r = requests.get(u, headers={"User-Agent": random.choice(USER_AGENTS)}, timeout=8)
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
                            "impact": imp,
                            "event": title,
                            "actual": "" if act in ("", "N/A", "-") else act,
                            "forecast": "" if fcst in ("", "N/A", "-") else fcst,
                            "previous": "" if prev in ("", "N/A", "-") else prev,
                        }
                    )
            except Exception:
                pass

    # 3. Záloha: yfinance ekonomický kalendář
    if not events:
        try:
            if hasattr(yf, "Calendars"):
                cal = yf.Calendars(start=mon_str, end=sun_str)
                df = cal.get_economic_events_calendar(limit=300)
                if df is not None and not df.empty:
                    c_dt = find_col(df, ["startdatetime", "date", "eventdate"])
                    c_ev = find_col(df, ["eventname", "event", "title", "name"])
                    c_ccy = find_col(df, ["country", "currency", "region"])
                    c_act = find_col(df, ["actual"])
                    c_fcst = find_col(df, ["consensus", "forecast", "estimate"])
                    c_prev = find_col(df, ["previous", "prior"])
                    for idx_r, row in df.iterrows():
                        raw_dt = row[c_dt] if c_dt else idx_r
                        d_iso = extract_date_in_week(raw_dt, mon_str, sun_str)
                        if not d_iso:
                            continue
                        title = str(row[c_ev]).strip() if (c_ev and pd.notna(row[c_ev])) else ""
                        if not title:
                            continue
                        t_str = ""
                        try:
                            dt_p = pd.to_datetime(raw_dt, errors="coerce")
                            if pd.notna(dt_p):
                                if getattr(dt_p, "tzinfo", None) is not None:
                                    dt_p = dt_p.tz_convert("Europe/Prague")
                                t_str = dt_p.strftime("%H:%M")
                        except Exception:
                            pass
                        low = title.lower()
                        imp = (
                            "HIGH"
                            if any(k in low for k in ("cpi", "fomc", "fed", "rate", "payroll", "gdp", "unemployment"))
                            else ("MEDIUM" if any(k in low for k in ("pmi", "retail", "ppi", "claims", "housing")) else "LOW")
                        )
                        events.append(
                            {
                                "date": d_iso,
                                "time": t_str,
                                "ccy": str(row[c_ccy]).strip().upper()[:4] if (c_ccy and pd.notna(row[c_ccy])) else "",
                                "impact": imp,
                                "event": title,
                                "actual": "" if not c_act or pd.isna(row[c_act]) else str(row[c_act]).strip(),
                                "forecast": "" if not c_fcst or pd.isna(row[c_fcst]) else str(row[c_fcst]).strip(),
                                "previous": "" if not c_prev or pd.isna(row[c_prev]) else str(row[c_prev]).strip(),
                            }
                        )
        except Exception:
            pass

    # 4. Záloha: Nasdaq ekonomický kalendář
    if not events:
        def _nasdaq_macro_day(d_s: str) -> list[dict]:
            out = []
            try:
                r = requests.get(
                    f"https://api.nasdaq.com/api/calendar/economicevents?date={d_s}",
                    headers=get_nasdaq_headers(),
                    timeout=7,
                )
                if r.status_code == 200:
                    rows = (r.json().get("data") or {}).get("rows") or []
                    for row in rows:
                        title = str(row.get("eventName") or "").strip()
                        if not title:
                            continue
                        low = title.lower()
                        imp = (
                            "HIGH"
                            if any(k in low for k in ("cpi", "fomc", "fed", "rate", "payroll", "gdp", "unemployment"))
                            else ("MEDIUM" if any(k in low for k in ("pmi", "retail", "ppi", "claims", "housing")) else "LOW")
                        )
                        out.append(
                            {
                                "date": d_s,
                                "time": str(row.get("gmt") or row.get("time") or "").strip(),
                                "ccy": str(row.get("country") or "").strip().upper()[:4],
                                "impact": imp,
                                "event": title,
                                "actual": str(row.get("actual") or "").strip(),
                                "forecast": str(row.get("consensus") or "").strip(),
                                "previous": str(row.get("previous") or "").strip(),
                            }
                        )
            except Exception:
                pass
            return out

        with ThreadPoolExecutor(max_workers=7) as ex:
            for fut in as_completed([ex.submit(_nasdaq_macro_day, d) for d in days]):
                events.extend(fut.result())

    seen = set()
    uniq = []
    for e in events:
        k = (e["date"], e["time"], e["ccy"], e["event"])
        if k not in seen:
            seen.add(k)
            uniq.append(e)
    uniq.sort(key=lambda x: (x["date"], x["time"], x["ccy"], x["event"]))
    return uniq


def fetch_splits(mon_str: str, sun_str: str) -> list[dict]:
    out = []
    try:
        r = requests.get(
            "https://api.nasdaq.com/api/calendar/splits",
            headers=get_nasdaq_headers(),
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
    cycle_id = get_cycle_id()
    mem = load_memory()
    cached = mem.get("weeks", {}).get(week_key)

    has_any = bool(
        cached
        and (
            len(cached.get("earnings", [])) > 0
            or len(cached.get("macro", [])) > 0
            or len(cached.get("splits", [])) > 0
        )
    )
    if not force_refresh and cached and cached.get("cycle_id") == cycle_id and has_any:
        return cached

    with ThreadPoolExecutor(max_workers=3) as ex:
        fe = ex.submit(fetch_earnings, mon_str, sun_str, user_tickers)
        fm = ex.submit(fetch_macro, mon_str, sun_str)
        fs = ex.submit(fetch_splits, mon_str, sun_str)
        earn_res = fe.result()
        mac_res = fm.result()
        spl_res = fs.result()

    bundle = {
        "cycle_id": cycle_id,
        "updated_at": datetime.now(ZoneInfo("Europe/Prague")).strftime("%d.%m.%Y %H:%M"),
        "earnings": earn_res,
        "macro": mac_res,
        "splits": spl_res,
        "diag": f"E:{len(earn_res)} | M:{len(mac_res)} | S:{len(spl_res)}",
    }
    if earn_res or mac_res or spl_res:
        mem.setdefault("weeks", {})[week_key] = bundle
        save_memory(mem, sync_git=force_refresh)
    return bundle


def call_llm(prompt_txt: str):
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


# --- HEADER & WEEK NAVIGATION ---
force_reload = False
with c_hdr_r:
    st.markdown('<div style="padding-top:20px;"></div>', unsafe_allow_html=True)
    if st.button(T["reload"], use_container_width=True, type="primary"):
        force_reload = True

curr_mon = today_prg - timedelta(days=today_prg.weekday())
sel_mon = curr_mon + timedelta(weeks=st.session_state.cal_week_offset)
sel_sun = sel_mon + timedelta(days=6)
mon_str = sel_mon.strftime("%Y-%m-%d")
sun_str = sel_sun.strftime("%Y-%m-%d")

if st.session_state.cal_week_offset == 0:
    week_label = T["this_w"]
elif st.session_state.cal_week_offset == -1:
    week_label = T["prev_w"]
elif st.session_state.cal_week_offset == 1:
    week_label = T["next_w"]
else:
    week_label = f"{sel_mon.day}.{sel_mon.month}. – {sel_sun.day}.{sel_sun.month}.{sel_sun.year}"

default_offset = 1 if today_prg.weekday() >= 5 else 0

n1, n2, n3, n4 = st.columns([1.2, 2.4, 1.2, 0.8])
with n1:
    if st.button(T["prev"], use_container_width=True):
        st.session_state.cal_week_offset -= 1
        st.rerun()
with n2:
    st.markdown(
        f'<div class="cal-week-title">{week_label}</div>'
        f'<div class="cal-week-sub">{sel_mon.strftime("%d.%m.%Y")} – {sel_sun.strftime("%d.%m.%Y")}</div>',
        unsafe_allow_html=True,
    )
with n3:
    if st.button(T["next"], use_container_width=True):
        st.session_state.cal_week_offset += 1
        st.rerun()
with n4:
    if st.session_state.cal_week_offset != default_offset and st.button(T["today"], use_container_width=True):
        st.session_state.cal_week_offset = default_offset
        st.rerun()

with st.spinner(T["loading"]):
    week_data = get_week_bundle(mon_str, sun_str, all_user_tickers, force_refresh=force_reload)

diag_str = f" · {week_data['diag']}" if week_data.get("diag") else ""
st.markdown(
    f'<div class="cal-cache-meta">{T["cache"].format(ts=week_data.get("updated_at", ""))}{diag_str}</div>',
    unsafe_allow_html=True,
)
st.markdown("---")

# --- TABS ---
tab_earn, tab_macro, tab_splits = st.tabs([T["tab_earn"], T["tab_macro"], T["tab_splits"]])

with tab_earn:
    fc1, fc2, fc3 = st.columns([1.8, 1.2, 1.5])
    scope = fc1.radio("SCOPE", [T["all"], T["port"], T["wl"]], horizontal=True, label_visibility="collapsed")
    view_mode = fc2.radio("VIEW", [T["grid"], T["list"]], horizontal=True, label_visibility="collapsed")
    q_e = fc3.text_input("QE", placeholder=T["search"], label_visibility="collapsed").strip().lower()

    earn_rows = []
    for it in week_data.get("earnings", []):
        tk = it["ticker"]
        if scope == T["port"] and tk not in portfolio_tickers:
            continue
        if scope == T["wl"] and tk not in watchlist_tickers:
            continue
        if q_e and q_e not in tk.lower() and q_e not in it["name"].lower():
            continue
        earn_rows.append(it)

    if not earn_rows:
        st.info(T["empty_e"])
    elif view_mode == T["grid"]:
        cols_html = ['<div class="cal-grid">']
        for d_off in range(5):
            d_obj = sel_mon + timedelta(days=d_off)
            d_iso = d_obj.strftime("%Y-%m-%d")
            day_items = [x for x in earn_rows if x["date"] == d_iso]
            bmo_items = [x for x in day_items if x.get("session") == "BMO"][:10]
            amc_items = [x for x in day_items if x.get("session") != "BMO"][:10]

            def _slot_cards(lst: list[dict]) -> str:
                out = []
                for x in lst:
                    tk = x["ticker"]
                    hi = "cal-tile-hi" if (tk in portfolio_tickers or tk in watchlist_tickers) else ""
                    logo = f"https://assets.parqet.com/logos/symbol/{tk}?format=png"
                    eps_txt = (
                        f'EPS {x["eps_act"]:.2f}'
                        if x.get("eps_act") is not None
                        else (f'Est {x["eps_est"]:.2f}' if x.get("eps_est") is not None else "")
                    )
                    out.append(
                        f'<div class="cal-tile {hi}">'
                        f'<img class="cal-tile-logo" src="{logo}" onerror="this.style.display=\'none\';" />'
                        f'<div class="cal-tile-tkr">{tk}</div>'
                        f'<div class="cal-tile-name">{x["name"]}</div>'
                        f'{f"<div class=\'cal-tile-eps\'>{eps_txt}</div>" if eps_txt else ""}'
                        f"</div>"
                    )
                return "".join(out)

            cols_html.append(
                f'<div class="cal-col">'
                f'<div class="cal-col-hdr">{fmt_day_short(d_obj)}</div>'
                f'<div class="cal-slots">'
                f'<div class="cal-slot"><div class="cal-slot-lbl">{T["bmo"]}</div>{_slot_cards(bmo_items)}</div>'
                f'<div class="cal-slot"><div class="cal-slot-lbl">{T["amc"]}</div>{_slot_cards(amc_items)}</div>'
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
            st.markdown(f'<div class="cal-day-hdr">{fmt_day_short(d_obj)}</div>', unsafe_allow_html=True)
            rows = ['<div class="cal-group-box">']
            for x in by_d[d_iso]:
                tk = x["ticker"]
                is_bmo = x.get("session") == "BMO"
                sess_lbl = T["bmo"] if is_bmo else T["amc"]
                s_cls = "cal-badge-bmo" if is_bmo else "cal-badge-amc"
                eps_s = (
                    f'EPS {x["eps_act"]:.2f}'
                    if x.get("eps_act") is not None
                    else (f'Est {x["eps_est"]:.2f}' if x.get("eps_est") is not None else "")
                )
                rows.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><span class="cal-ticker">{tk}</span><span class="cal-name">{x["name"]}</span><span class="cal-badge {s_cls}">{sess_lbl}</span></div>'
                    f'<div class="cal-right">{eps_s}</div></div>'
                )
            rows.append("</div>")
            st.markdown("".join(rows), unsafe_allow_html=True)

with tab_macro:
    st.markdown(
        f'<div class="cal-legend">'
        f'<div><span class="imp-dot imp-high"></span><span>{T["leg_h"]}</span></div>'
        f'<div><span class="imp-dot imp-med"></span><span>{T["leg_m"]}</span></div>'
        f'<div><span class="imp-dot imp-low"></span><span>{T["leg_l"]}</span></div>'
        f"</div>",
        unsafe_allow_html=True,
    )
    mc1, mc2 = st.columns([2.2, 1.6])
    imp_f = mc1.radio("IMP", [T["imp_all"], T["imp_hm"], T["imp_h"]], horizontal=True, label_visibility="collapsed")
    q_m = mc2.text_input("QM", placeholder=T["search"], label_visibility="collapsed").strip().lower()

    mac_rows = []
    for ev in week_data.get("macro", []):
        imp = ev.get("impact", "LOW")
        if imp_f == T["imp_h"] and imp != "HIGH":
            continue
        if imp_f == T["imp_hm"] and imp not in ("HIGH", "MEDIUM"):
            continue
        if q_m and q_m not in ev["event"].lower() and q_m not in ev.get("ccy", "").lower():
            continue
        mac_rows.append(ev)

    if not mac_rows:
        st.info(T["empty_m"])
    else:
        body = []
        for ev in mac_rows:
            imp = ev.get("impact", "LOW")
            dot_cls = "imp-high" if imp == "HIGH" else ("imp-med" if imp == "MEDIUM" else "imp-low")
            d_obj = datetime.strptime(ev["date"], "%Y-%m-%d").date()
            ccy_html = f'<span class="mac-ccy">{ev["ccy"]}</span>' if ev.get("ccy") else ""
            body.append(
                "<tr>"
                f'<td class="mac-date-cell">{fmt_day_short(d_obj)}</td>'
                f'<td class="mac-date-cell">{ev.get("time", "")}</td>'
                f"<td>{ccy_html}</td>"
                f'<td><span class="imp-dot {dot_cls}"></span></td>'
                f"<td>{ev['event']}</td>"
                f'<td class="num"><b>{ev.get("actual", "")}</b></td>'
                f'<td class="num">{ev.get("forecast", "")}</td>'
                f'<td class="num" style="color:#71717A;">{ev.get("previous", "")}</td>'
                "</tr>"
            )
        table_html = (
            '<div class="mac-table-wrap"><table class="mac-table"><thead><tr>'
            f'<th>{T["col_date"]}</th><th>{T["col_time"]}</th><th>{T["col_ccy"]}</th><th>{T["col_imp"]}</th>'
            f'<th>{T["col_event"]}</th><th class="num">{T["col_act"]}</th><th class="num">{T["col_fcst"]}</th><th class="num">{T["col_prev"]}</th>'
            f'</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
        )
        st.markdown(table_html, unsafe_allow_html=True)

with tab_splits:
    sp_rows = week_data.get("splits", [])
    if not sp_rows:
        st.info(T["empty_s"])
    else:
        by_d = {}
        for sp in sp_rows:
            by_d.setdefault(sp["date"], []).append(sp)
        for d_iso in sorted(by_d.keys()):
            d_obj = datetime.strptime(d_iso, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{fmt_day_short(d_obj)}</div>', unsafe_allow_html=True)
            rows = ['<div class="cal-group-box">']
            for sp in by_d[d_iso]:
                rows.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><span class="cal-ticker">{sp["ticker"]}</span><span class="cal-name">{sp["name"]}</span></div>'
                    f'<div class="cal-right">{sp["ratio"]}</div></div>'
                )
            rows.append("</div>")
            st.markdown("".join(rows), unsafe_allow_html=True)

st.markdown("---")
if st.button(T["ai_btn"], use_container_width=True):
    if not api_key or not selected_model:
        st.warning(T["ai_missing"])
    else:
        with st.spinner(T["ai_spin"]):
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
                res = call_llm(prompt)
                if res:
                    with st.container(border=True):
                        st.markdown(res)
            except Exception as e:
                st.error(f"AI Error: {e}")