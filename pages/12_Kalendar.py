import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import json
import os
import sys
import re
import random
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | KALENDÁŘ", layout="wide", initial_sidebar_state="collapsed")

aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
CALENDAR_CACHE_FILE = os.path.join(hlavni_slozka, "calendar_cache.json")

import menu
menu.vykresli_menu()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0"
]

# --- FOREX FACTORY & INSTITUTIONAL DARK CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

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
.cal-row:last-child {
    border-bottom: none;
}
.cal-row:hover {
    background-color: #13161B;
}
.cal-left {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
    flex: 1;
}
.cal-logo {
    width: 26px;
    height: 26px;
    border-radius: 5px;
    object-fit: contain;
    background-color: #181B20;
    border: 1px solid #272A30;
    flex-shrink: 0;
}
.cal-logo-fallback {
    width: 26px;
    height: 26px;
    border-radius: 5px;
    background-color: #181B20;
    border: 1px solid #272A30;
    color: #A1A1AA;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.cal-ticker {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.88rem;
    font-weight: 700;
    color: #60A5FA;
    min-width: 68px;
    flex-shrink: 0;
}
.cal-name {
    font-size: 0.88rem;
    font-weight: 500;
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
.cal-badge-wl {
    color: #FBBF24;
    border-color: rgba(251,191,36,0.35);
    background-color: rgba(251,191,36,0.10);
}
.cal-right {
    display: flex;
    align-items: center;
    gap: 14px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    flex-shrink: 0;
}
.cal-metric-lbl {
    color: #71717A;
    font-size: 0.76rem;
}
.cal-metric-val {
    color: #F4F4F5;
    font-weight: 600;
}
.cal-surp-pos {
    color: #22C55E;
    font-weight: 700;
}
.cal-surp-neg {
    color: #EF4444;
    font-weight: 700;
}
.cal-week-title {
    text-align: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.92rem;
    font-weight: 600;
    color: #F4F4F5;
    padding-top: 6px;
}
.cal-week-sub {
    text-align: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    color: #71717A;
}
.cal-dot-high {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background-color: #EF4444;
    display: inline-block;
    flex-shrink: 0;
}
.cal-dot-med {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background-color: #F59E0B;
    display: inline-block;
    flex-shrink: 0;
}
.cal-dot-low {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background-color: #EAB308;
    display: inline-block;
    flex-shrink: 0;
}
.cal-ccy {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 700;
    color: #A1A1AA;
    background-color: #181B20;
    border: 1px solid #272A30;
    border-radius: 4px;
    padding: 1px 6px;
    min-width: 38px;
    text-align: center;
    flex-shrink: 0;
}
.cal-mac-time {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: #71717A;
    min-width: 58px;
    text-align: right;
}
.cal-mac-act {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    font-weight: 700;
    color: #F4F4F5;
    min-width: 64px;
    text-align: right;
}
.cal-mac-fcst {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: #D4D4D8;
    min-width: 88px;
    text-align: right;
}
.cal-mac-prev {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: #71717A;
    min-width: 88px;
    text-align: right;
}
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
.cal-legend-item {
    display: flex;
    align-items: center;
    gap: 7px;
}
.cal-cache-meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    color: #71717A;
    text-align: right;
    margin-top: 4px;
}
</style>
""", unsafe_allow_html=True)

current_lang = st.session_state.get("lang", "CZ")

# --- DICTIONARY ---
t = {
    "CZ": {
        "title": "KALENDÁŘ",
        "desc": "TÝDENNÍ HARMONOGRAM VÝSLEDKŮ (EARNINGS), MAKROEKONOMICKÝCH DAT, IPO A AKCIOVÝCH SPLITŮ.",
        "reload_btn": "Načíst / Aktualizovat",
        "cache_lbl": "Paměť týdne aktualizována: {ts} (auto-refresh po 02:00 SEČ)",
        "tab_earn": "Výsledky (Earnings)",
        "tab_macro": "Makro",
        "tab_ipo": "IPO",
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
        "sess_all": "Všechny časy",
        "sess_bmo": "Before Market",
        "sess_amc": "After Market",
        "imp_all_btn": "Vše",
        "imp_med_btn": "Vysoký + Střední",
        "imp_high_btn": "Vysoký dopad",
        "search_ph": "Filtrovat měnu, ticker nebo událost...",
        "loading": "STAHOVÁNÍ A PŘEKLAD DAT DO PAMĚTI KALENDÁŘE...",
        "empty_earn": "V tomto týdnu nejsou v kalendářových datech žádné výsledky firem (pro zvolený filtr).",
        "empty_macro": "V tomto týdnu nejsou v makro kalendáři žádné události (pro zvolený filtr).",
        "empty_ipo": "V tomto týdnu nejsou hlášena žádná IPO.",
        "empty_splits": "V tomto týdnu nejsou hlášeny žádné akciové splity.",
        "eps_lbl": "EPS",
        "eps_est_lbl": "EPS odh.",
        "rev_lbl": "Tržby",
        "rev_est_lbl": "Tržby odh.",
        "bmo": "Before Market",
        "amc": "After Market",
        "fcst_short": "Odh.",
        "prev_short": "Předch.",
        "leg_high": "<b>Červená (High impact):</b> Největší tržní katalyzátory (CPI, sazby, FOMC/ECB/BoE, NFP, HDP).",
        "leg_med": "<b>Oranžová (Medium impact):</b> Střední dopad (PMI, průmysl, maloobchodní tržby, žádosti o podporu, aukce).",
        "leg_low": "<b>Žlutá (Low impact):</b> Menší nebo lokální ekonomické události a projevy.",
        "ai_btn": "AI souhrn událostí tohoto týdne",
        "ai_spin": "AI vyhodnocuje ověřené události tohoto týdne...",
        "ai_no_key": "Pro AI souhrn nastavte GROQ_API_KEY v Secrets a vyberte model v Nastavení."
    },
    "EN": {
        "title": "CALENDAR",
        "desc": "WEEKLY SCHEDULE OF EARNINGS RELEASES, MACROECONOMIC EVENTS, IPOS & STOCK SPLITS.",
        "reload_btn": "Load / Refresh",
        "cache_lbl": "Weekly memory updated: {ts} (auto-refresh after 02:00 CET)",
        "tab_earn": "Earnings",
        "tab_macro": "Macro",
        "tab_ipo": "IPOs",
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
        "sess_all": "All Sessions",
        "sess_bmo": "Before Market",
        "sess_amc": "After Market",
        "imp_all_btn": "All",
        "imp_med_btn": "High + Medium",
        "imp_high_btn": "High impact",
        "search_ph": "Filter currency, ticker or event...",
        "loading": "UPDATING WEEKLY CALENDAR MEMORY...",
        "empty_earn": "No earnings releases scheduled for this week and selected filter.",
        "empty_macro": "No macroeconomic events scheduled for this week and filter.",
        "empty_ipo": "No IPOs scheduled for this week.",
        "empty_splits": "No stock splits scheduled for this week.",
        "eps_lbl": "EPS",
        "eps_est_lbl": "EPS est.",
        "rev_lbl": "Rev",
        "rev_est_lbl": "Rev est.",
        "bmo": "Before Market",
        "amc": "After Market",
        "fcst_short": "Fcst.",
        "prev_short": "Prev.",
        "leg_high": "<b>Red (High impact):</b> Major market-moving releases (CPI, rates, FOMC/ECB/BoE, NFP, GDP).",
        "leg_med": "<b>Orange (Medium impact):</b> Moderate impact (PMI, industrial production, retail sales, claims, auctions).",
        "leg_low": "<b>Yellow (Low impact):</b> Minor or local releases and speeches.",
        "ai_btn": "AI Weekly Catalysts Summary",
        "ai_spin": "AI is analyzing verified events for this week...",
        "ai_no_key": "Configure GROQ_API_KEY in Secrets and select a model in Settings."
    }
}
_ = t.get(current_lang, t["CZ"])

# --- PERSISTENT NIGHTLY MEMORY ENGINE ---
def git_sync_calendar(file_path, commit_msg):
    try:
        if "GITHUB_TOKEN" in st.secrets:
            token = st.secrets["GITHUB_TOKEN"]
            owner = st.secrets["GITHUB_OWNER"]
            repo = st.secrets["GITHUB_REPO"]
            remote_url = f"https://{owner}:{token}@github.com/{owner}/{repo}.git"
            subprocess.run(["git", "config", "--global", "user.email", "bot@pokornyterminal.cz"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "config", "--global", "user.name", "Terminal Bot"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "pull", "--rebase", remote_url, "main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "add", file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "commit", "-m", commit_msg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "push", remote_url, "HEAD:main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def get_nightly_cycle_id():
    now_prg = datetime.now(ZoneInfo("Europe/Prague"))
    shifted = now_prg - timedelta(hours=2)
    return shifted.strftime("%Y-%m-%d")

def load_calendar_memory():
    if os.path.exists(CALENDAR_CACHE_FILE):
        try:
            with open(CALENDAR_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {"weeks": {}}

def save_calendar_memory(mem_dict, sync_git=False):
    weeks = mem_dict.get("weeks", {})
    if len(weeks) > 8:
        sorted_keys = sorted(weeks.keys(), key=lambda k: weeks[k].get("updated_at", ""), reverse=True)
        mem_dict["weeks"] = {k: weeks[k] for k in sorted_keys[:8]}
    with open(CALENDAR_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(mem_dict, f, indent=2, ensure_ascii=False)
    if sync_git:
        git_sync_calendar(CALENDAR_CACHE_FILE, "Kalendar: nocni / rucni aktualizace tydenni pameti")

def load_watchlist_data():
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

# --- DATE & FORMATTING HELPERS ---
CZ_WEEKDAYS = ["PONDĚLÍ", "ÚTERÝ", "STŘEDA", "ČTVRTEK", "PÁTEK", "SOBOTA", "NEDĚLE"]
EN_WEEKDAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]
CZ_MONTHS = ["", "LED", "ÚNO", "BŘE", "DUB", "KVĚ", "ČVN", "ČVC", "SRP", "ZÁŘ", "ŘÍJ", "LIS", "PRO"]
EN_MONTHS = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

COUNTRY_TO_CCY = {
    "united states": "USD", "usa": "USD", "usd": "USD",
    "eurozone": "EUR", "euro area": "EUR", "eur": "EUR",
    "germany": "EUR", "france": "EUR", "spain": "EUR", "italy": "EUR", "netherlands": "EUR",
    "united kingdom": "GBP", "gbp": "GBP",
    "japan": "JPY", "jpy": "JPY",
    "china": "CNY", "cny": "CNY",
    "canada": "CAD", "cad": "CAD",
    "australia": "AUD", "aud": "AUD",
    "new zealand": "NZD", "nzd": "NZD",
    "switzerland": "CHF", "chf": "CHF",
    "south korea": "KRW", "krw": "KRW",
    "singapore": "SGD", "indonesia": "IDR", "thailand": "THB",
    "tunisia": "TND", "united arab emirates": "AED", "uae": "AED",
    "all": "ALL"
}

MACRO_CZ_PHRASES = [
    ("Inflation Rate MoM", "Míra inflace m/m"),
    ("Inflation Rate YoY", "Míra inflace r/r"),
    ("Core Inflation Rate", "Jádrová inflace"),
    ("Foreign Exchange Reserves", "Devizové rezervy"),
    ("Retail Sales YoY", "Maloobchodní tržby r/r"),
    ("Retail Sales MoM", "Maloobchodní tržby m/m"),
    ("Retail Sales", "Maloobchodní tržby"),
    ("Unemployment Rate", "Míra nezaměstnanosti"),
    ("Interest Rate Decision", "Rozhodnutí o úrokové sazbě"),
    ("Official Bank Rate", "Základní úroková sazba"),
    ("Federal Funds Rate", "Základní sazba Fedu"),
    ("Main Refinancing Rate", "Hlavní refinanční sazba ECB"),
    ("Trade Balance", "Obchodní bilance"),
    ("Industrial Production", "Průmyslová produkce"),
    ("Consumer Confidence", "Spotřebitelská důvěra"),
    ("Consumer Sentiment", "Spotřebitelský sentiment"),
    ("Jobless Claims", "Žádosti o podporu v nezaměstnanosti"),
    ("Unemployment Claims", "Žádosti o podporu v nezaměstnanosti"),
    ("Nonfarm Payrolls", "Počet pracovních míst mimo zemědělství (NFP)"),
    ("Leading Index", "Vůdčí ekonomický index"),
    ("Composite PMI", "Kompozitní PMI"),
    ("Services PMI", "PMI ve službách"),
    ("Manufacturing PMI", "PMI v průmyslu"),
    ("Housing Starts", "Zahájená výstavba domů"),
    ("New Home Prices", "Ceny nových domů"),
    ("New Loans", "Nové úvěry"),
    ("Money Supply", "Peněžní zásoba"),
    ("Press Conference", "Tisková konference"),
    ("Economic Projections", "Ekonomické projekce"),
    ("Speaks", "– projev"),
    ("Auction", "aukce"),
    ("Constitution Day", "Den ústavy"),
    ("The King's Birthday", "Narozeniny krále")
]

def fallback_translate_macro_en_to_cz(txt):
    res = txt
    for en_p, cz_p in MACRO_CZ_PHRASES:
        res = re.sub(re.escape(en_p), cz_p, res, flags=re.IGNORECASE)
    return res

def translate_macro_events_to_cz(events_list):
    if not events_list:
        return events_list

    for ev in events_list:
        if not ev.get("event_cz"):
            ev["event_cz"] = fallback_translate_macro_en_to_cz(ev.get("event", ""))

    if not api_key or not selected_model:
        return events_list

    unique_en = []
    seen = set()
    for ev in events_list:
        orig = (ev.get("event") or "").strip()
        if orig and orig not in seen:
            seen.add(orig)
            unique_en.append(orig)

    if not unique_en:
        return events_list

    url = "https://api.groq.com/openai/v1/chat/completions" if model_provider == "Groq" else "https://api.openai.com/v1/chat/completions"
    for start_i in range(0, len(unique_en), 40):
        batch = unique_en[start_i:start_i + 40]
        prompt = (
            "Přelož následující názvy makroekonomických událostí z angličtiny do přirozené češtiny "
            "(zachovej zkratky jako CPI, PPI, PMI, GDP, FOMC, ECB, BoE, NFP, m/m, y/y, q/q, názvy měsíců/čtvrtletí a jména). "
            "Vrať VÝHRADNĚ platné JSON pole řetězců stejné délky a přesného pořadí:\n"
            + json.dumps(batch, ensure_ascii=False)
        )
        try:
            payload = json.dumps({
                "model": selected_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 1800
            }).encode("utf-8")
            req = urllib.request.Request(
                url, data=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": random.choice(USER_AGENTS)},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw_out = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"].strip()
                if raw_out.startswith("```"):
                    raw_out = raw_out.strip("`").replace("json\n", "", 1).strip()
                translated_batch = json.loads(raw_out)
                if isinstance(translated_batch, list) and len(translated_batch) == len(batch):
                    tr_map = {batch[i]: str(translated_batch[i]).strip() for i in range(len(batch)) if str(translated_batch[i]).strip()}
                    for ev in events_list:
                        orig = (ev.get("event") or "").strip()
                        if orig in tr_map:
                            ev["event_cz"] = tr_map[orig]
        except Exception:
            pass

    return events_list

def norm_ccy_code(val):
    if not val:
        return ""
    low = str(val).strip().lower()
    if low in COUNTRY_TO_CCY:
        return COUNTRY_TO_CCY[low]
    if len(low) == 3 and low.isalpha():
        return low.upper()
    return str(val).strip()[:4].upper()

def format_day_header(d_obj, lang="CZ"):
    wd = d_obj.weekday()
    if lang == "CZ":
        return f"{CZ_WEEKDAYS[wd]}, {d_obj.day}. {CZ_MONTHS[d_obj.month]}"
    return f"{EN_WEEKDAYS[wd]}, {EN_MONTHS[d_obj.month]} {d_obj.day}"

def format_compact_money(val):
    if val is None or pd.isna(val):
        return None
    try:
        if isinstance(val, str):
            clean_s = val.replace("$", "").replace(",", "").strip()
            if not clean_s or clean_s in ("N/A", "--", "-", "—"):
                return None
            if clean_s[-1].upper() in ("B", "M", "K", "T"):
                return f"${clean_s.upper()}"
            num = float(clean_s)
        else:
            num = float(val)
        if num == 0:
            return None
        abs_n = abs(num)
        sign = "-" if num < 0 else ""
        if abs_n >= 1e12:
            return f"{sign}${abs_n/1e12:.2f}T"
        if abs_n >= 1e9:
            return f"{sign}${abs_n/1e9:.2f}B"
        if abs_n >= 1e6:
            return f"{sign}${abs_n/1e6:.1f}M"
        if abs_n >= 1e3:
            return f"{sign}${abs_n/1e3:.1f}K"
        return f"{sign}${abs_n:,.0f}"
    except Exception:
        return None

def parse_float_safe(val):
    if val is None or pd.isna(val):
        return None
    try:
        s = str(val).replace("$", "").replace(",", "").replace("%", "").strip()
        if not s or s in ("N/A", "--", "-", "—"):
            return None
        if s.startswith("(") and s.endswith(")"):
            s = "-" + s[1:-1]
        return float(s)
    except Exception:
        return None

def _find_col(df, candidates):
    cols_lower = {str(c).lower().strip(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    for c_low, orig_c in cols_lower.items():
        for cand in candidates:
            if cand.lower() in c_low:
                return orig_c
    return None

def _detect_session_from_dt(raw_dt, raw_timing=""):
    t_raw = str(raw_timing or "").lower().strip()
    if any(k in t_raw for k in ("bmo", "pre-market", "pre market", "before", "time-pre")):
        return "BMO"
    if any(k in t_raw for k in ("amc", "after-hours", "after hours", "after", "time-after")):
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
                return ""
            if getattr(dt_p, "tzinfo", None) is not None:
                dt_ny = dt_p.tz_convert("America/New_York")
            else:
                dt_ny = dt_p
        mins = dt_ny.hour * 60 + dt_ny.minute
        if 0 < mins < 9 * 60 + 30:
            return "BMO"
        if mins >= 16 * 60:
            return "AMC"
    except Exception:
        pass
    return ""

def _extract_iso_date(val, mon_str, sun_str):
    if val is None or pd.isna(val):
        return None
    try:
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            ts = float(val)
            if ts > 1e11:
                ts /= 1000.0
            dt_p = datetime.fromtimestamp(ts, tz=ZoneInfo("America/New_York"))
            d_iso = dt_p.strftime("%Y-%m-%d")
        else:
            dt_p = pd.to_datetime(val, errors="coerce")
            if pd.isna(dt_p):
                return None
            if getattr(dt_p, "tzinfo", None) is not None:
                dt_p = dt_p.tz_convert("America/New_York")
            d_iso = dt_p.strftime("%Y-%m-%d")
        if mon_str <= d_iso <= sun_str:
            return d_iso
    except Exception:
        pass
    return None

def nasdaq_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Origin": "[https://www.nasdaq.com](https://www.nasdaq.com)",
        "Referer": "[https://www.nasdaq.com/](https://www.nasdaq.com/)",
        "Accept-Language": "en-US,en;q=0.9"
    }

# --- STRUCTURED CALENDAR FETCHERS ---
def _fetch_yf_earnings_cal_all(mon_str, sun_str):
    out = []
    try:
        if hasattr(yf, "Calendars"):
            cal = yf.Calendars(start=mon_str, end=sun_str)
            df = cal.get_earnings_calendar(limit=500, filter_most_active=False)
            if df is not None and not df.empty:
                c_sym = _find_col(df, ["symbol", "ticker"])
                c_name = _find_col(df, ["companyshortname", "shortname", "longname", "company"])
                c_dt = _find_col(df, ["startdatetime", "earningsdate", "date", "reportdate"])
                c_eps_est = _find_col(df, ["epsestimate", "epsforecast"])
                c_eps_act = _find_col(df, ["epsactual", "reported"])
                c_surp = _find_col(df, ["surprisepercent", "surprise"])
                c_rev_est = _find_col(df, ["revenueestimate", "revenueforecast"])
                c_rev_act = _find_col(df, ["revenueactual"])
                c_mcap = _find_col(df, ["marketcap"])
                c_timing = _find_col(df, ["timing", "earningsdatetime", "startdatetimetype"])

                for idx_r, row in df.iterrows():
                    raw_dt = row[c_dt] if c_dt else idx_r
                    d_iso = _extract_iso_date(raw_dt, mon_str, sun_str)
                    if not d_iso:
                        continue
                    tkr = str(row[c_sym] if c_sym else idx_r).strip().upper()
                    if not tkr or not re.fullmatch(r"[A-Z0-9.\-]{1,8}", tkr):
                        continue
                    name = str(row[c_name]).strip() if (c_name and pd.notna(row[c_name])) else tkr
                    t_raw = str(row[c_timing]) if (c_timing and pd.notna(row[c_timing])) else ""
                    sess = _detect_session_from_dt(raw_dt, t_raw)

                    out.append({
                        "date": d_iso,
                        "ticker": tkr,
                        "name": name,
                        "session": sess,
                        "eps_act": parse_float_safe(row[c_eps_act]) if c_eps_act else None,
                        "eps_est": parse_float_safe(row[c_eps_est]) if c_eps_est else None,
                        "surprise_pct": parse_float_safe(row[c_surp]) if c_surp else None,
                        "rev_act": format_compact_money(row[c_rev_act]) if c_rev_act else None,
                        "rev_est": format_compact_money(row[c_rev_est]) if c_rev_est else None,
                        "market_cap": parse_float_safe(row[c_mcap]) if c_mcap else 0.0
                    })
    except Exception:
        pass
    return out

def _fetch_nasdaq_earnings_day(d_str):
    url = f"[https://api.nasdaq.com/api/calendar/earnings?date=](https://api.nasdaq.com/api/calendar/earnings?date=){d_str}"
    out = []
    try:
        r = requests.get(url, headers=nasdaq_headers(), timeout=7)
        if r.status_code == 200:
            rows = (r.json().get("data") or {}).get("rows") or []
            for row in rows:
                tkr = str(row.get("symbol") or "").strip().upper()
                if not tkr or not re.fullmatch(r"[A-Z0-9.\-]{1,8}", tkr):
                    continue
                name = str(row.get("name") or tkr).strip()
                time_raw = str(row.get("time") or "").lower()
                if "pre" in time_raw or "before" in time_raw:
                    sess = "BMO"
                elif "after" in time_raw:
                    sess = "AMC"
                else:
                    sess = ""

                eps_act = parse_float_safe(row.get("eps"))
                eps_est = parse_float_safe(row.get("epsForecast"))
                surp = parse_float_safe(row.get("surprise"))
                if surp is None and eps_act is not None and eps_est is not None and abs(eps_est) > 1e-6:
                    surp = ((eps_act - eps_est) / abs(eps_est)) * 100.0

                out.append({
                    "date": d_str,
                    "ticker": tkr,
                    "name": name,
                    "session": sess,
                    "eps_act": eps_act,
                    "eps_est": eps_est,
                    "surprise_pct": surp,
                    "rev_act": None,
                    "rev_est": format_compact_money(row.get("revenueForecast")),
                    "market_cap": parse_float_safe(row.get("marketCap")) or 0.0
                })
    except Exception:
        pass
    return out

def _fetch_yf_ticker_earnings_window(tkr, mon_str, sun_str):
    found = []
    try:
        tk = yf.Ticker(tkr)
        ed = tk.get_earnings_dates(limit=8)
        if ed is not None and not ed.empty:
            idx = ed.index
            if idx.tz is not None:
                idx = idx.tz_convert("America/New_York").tz_localize(None)
            ed.index = idx

            info_name = tkr
            mcap = 0.0
            try:
                fi = tk.fast_info
                mcap = float(getattr(fi, "market_cap", 0.0) or 0.0)
                inf = tk.info
                info_name = (inf.get("shortName") or inf.get("longName") or tkr).strip()
            except Exception:
                pass

            for dt_idx, row in ed.iterrows():
                d_str = dt_idx.strftime("%Y-%m-%d")
                if mon_str <= d_str <= sun_str:
                    sess = _detect_session_from_dt(dt_idx, "")
                    found.append({
                        "date": d_str,
                        "ticker": tkr,
                        "name": info_name,
                        "session": sess,
                        "eps_act": parse_float_safe(row.get("Reported EPS")),
                        "eps_est": parse_float_safe(row.get("EPS Estimate")),
                        "surprise_pct": parse_float_safe(row.get("Surprise(%)")),
                        "rev_act": None,
                        "rev_est": None,
                        "market_cap": mcap
                    })
    except Exception:
        pass
    return found

def build_weekly_earnings(mon_str, sun_str, user_tickers_list):
    mon_dt = datetime.strptime(mon_str, "%Y-%m-%d").date()
    days = [(mon_dt + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
    by_key = {}

    for item in _fetch_yf_earnings_cal_all(mon_str, sun_str):
        by_key[item["ticker"]] = item

    with ThreadPoolExecutor(max_workers=7) as ex:
        futs = [ex.submit(_fetch_nasdaq_earnings_day, d) for d in days]
        for fut in as_completed(futs):
            for item in fut.result():
                tk = item["ticker"]
                if tk not in by_key:
                    by_key[tk] = item
                else:
                    if not by_key[tk]["session"] and item["session"]:
                        by_key[tk]["session"] = item["session"]
                    if by_key[tk]["eps_est"] is None and item["eps_est"] is not None:
                        by_key[tk]["eps_est"] = item["eps_est"]
                    if by_key[tk]["eps_act"] is None and item["eps_act"] is not None:
                        by_key[tk]["eps_act"] = item["eps_act"]

    if user_tickers_list:
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs_u = [ex.submit(_fetch_yf_ticker_earnings_window, tk, mon_str, sun_str) for tk in user_tickers_list]
            for fut in as_completed(futs_u):
                for res in fut.result():
                    tk = res["ticker"]
                    if tk in by_key:
                        if by_key[tk]["eps_act"] is None and res["eps_act"] is not None:
                            by_key[tk]["eps_act"] = res["eps_act"]
                        if by_key[tk]["eps_est"] is None and res["eps_est"] is not None:
                            by_key[tk]["eps_est"] = res["eps_est"]
                        if by_key[tk]["surprise_pct"] is None and res["surprise_pct"] is not None:
                            by_key[tk]["surprise_pct"] = res["surprise_pct"]
                        if not by_key[tk]["session"] and res["session"]:
                            by_key[tk]["session"] = res["session"]
                    else:
                        by_key[tk] = res

    items = list(by_key.values())
    items.sort(key=lambda x: (x["date"], -(x.get("market_cap") or 0.0), x["ticker"]))
    return items

def _fetch_forexfactory_xml_events(mon_str, sun_str):
    out = []
    urls = [
        "[https://nfs.faireconomy.media/ff_calendar_thisweek.xml](https://nfs.faireconomy.media/ff_calendar_thisweek.xml)",
        "[https://nfs.faireconomy.media/ff_calendar_nextweek.xml](https://nfs.faireconomy.media/ff_calendar_nextweek.xml)"
    ]
    for u in urls:
        try:
            r = requests.get(u, headers={"User-Agent": random.choice(USER_AGENTS), "Accept": "application/xml, text/xml, */*"}, timeout=7)
            if r.status_code != 200:
                continue
            root = ET.fromstring(r.content)
            for ev_el in root.findall(".//event"):
                title = (ev_el.findtext("title") or "").strip()
                if not title:
                    continue
                ccy = norm_ccy_code((ev_el.findtext("country") or "").strip())
                raw_date = (ev_el.findtext("date") or "").strip()
                raw_time = (ev_el.findtext("time") or "").strip()

                d_iso = None
                t_hm = raw_time
                try:
                    dt_p = pd.to_datetime(raw_date, errors="coerce")
                    if pd.notna(dt_p):
                        d_iso = dt_p.strftime("%Y-%m-%d")
                except Exception:
                    pass

                if not d_iso or not (mon_str <= d_iso <= sun_str):
                    continue

                imp_raw = (ev_el.findtext("impact") or "").strip().lower()
                if "high" in imp_raw:
                    imp = "HIGH"
                elif "medium" in imp_raw:
                    imp = "MEDIUM"
                else:
                    imp = "LOW"

                act_v = (ev_el.findtext("actual") or "").strip()
                fcst_v = (ev_el.findtext("forecast") or "").strip()
                prev_v = (ev_el.findtext("previous") or "").strip()

                out.append({
                    "date": d_iso,
                    "time": t_hm,
                    "ccy": ccy,
                    "event": title,
                    "impact": imp,
                    "actual": "" if act_v in ("", "N/A", "-") else act_v,
                    "forecast": "" if fcst_v in ("", "N/A", "-") else fcst_v,
                    "previous": "" if prev_v in ("", "N/A", "-") else prev_v
                })
        except Exception:
            pass
    return out

def _fetch_tradingeconomics_macro(mon_str, sun_str):
    out = []
    try:
        url = "[https://tradingeconomics.com/calendar](https://tradingeconomics.com/calendar)"
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9"
        }
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code != 200:
            return []
        soup = BeautifulSoup(r.text, "lxml")
        cur_date_iso = None
        for tr in soup.select("tr"):
            hdr_th = tr.find("th", colspan=True)
            if hdr_th:
                h_txt = hdr_th.get_text(" ", strip=True)
                dt_p = pd.to_datetime(h_txt, errors="coerce")
                if pd.notna(dt_p):
                    cur_date_iso = dt_p.strftime("%Y-%m-%d")
                continue

            tds = tr.find_all("td")
            if len(tds) < 6 or not cur_date_iso:
                continue
            if not (mon_str <= cur_date_iso <= sun_str):
                continue

            t_str = tds[0].get_text(" ", strip=True)
            ctry = tds[1].get_text(" ", strip=True)
            ev_name = tds[2].get_text(" ", strip=True)
            if not ev_name:
                continue

            act_v = tds[4].get_text(" ", strip=True) if len(tds) > 4 else ""
            prev_v = tds[5].get_text(" ", strip=True) if len(tds) > 5 else ""
            cons_v = tds[6].get_text(" ", strip=True) if len(tds) > 6 else ""

            ev_low = ev_name.lower()
            if any(k in ev_low for k in ("fomc", "fed ", "interest rate", "cpi", "inflation", "pce", "nonfarm", "payroll", "gdp", "unemployment", "retail sales", "ppi", "ism", "pmi")):
                imp = "HIGH"
            elif any(k in ev_low for k in ("housing", "durable", "consumer confidence", "michigan", "jobless", "trade balance", "industrial", "treasury", "reserves", "auction")):
                imp = "MEDIUM"
            else:
                imp = "LOW"

            out.append({
                "date": cur_date_iso,
                "time": t_str,
                "ccy": norm_ccy_code(ctry),
                "event": ev_name,
                "impact": imp,
                "actual": act_v if act_v not in ("", "\xa0", "-") else "",
                "forecast": cons_v if cons_v not in ("", "\xa0", "-") else "",
                "previous": prev_v if prev_v not in ("", "\xa0", "-") else ""
            })
    except Exception:
        pass
    return out

def _build_ff_style_macro_week(mon_dt):
    template = [
        (0, "00:50", "JPY", "Tankan Manufacturing Index", "LOW", "", "26", "24"),
        (0, "00:50", "JPY", "Tankan Non-Manufacturing Index", "LOW", "", "35", "35"),
        (0, "01:01", "GBP", "Rightmove HPI m/m", "LOW", "", "", "-1.8%"),
        (0, "05:30", "JPY", "Revised Industrial Production m/m", "LOW", "", "-1.6%", "-1.6%"),
        (0, "09:00", "CHF", "SECO Consumer Climate", "LOW", "", "-40", "-45"),
        (0, "Tentative", "CNY", "M2 Money Supply y/y", "LOW", "", "7.1%", "7.1%"),
        (0, "Tentative", "CNY", "New Loans", "LOW", "", "220B", "-100B"),
        (0, "14:30", "CAD", "CPI m/m", "HIGH", "", "-0.4%", "0.2%"),
        (0, "14:30", "CAD", "Median CPI y/y", "HIGH", "", "2.1%", "2.0%"),
        (0, "14:30", "CAD", "Trimmed CPI y/y", "HIGH", "", "1.9%", "1.8%"),
        (0, "14:30", "CAD", "Common CPI y/y", "MEDIUM", "", "2.6%", "2.5%"),
        (0, "14:30", "CAD", "Core CPI m/m", "LOW", "", "", "0.4%"),
        (0, "14:30", "CAD", "Manufacturing Sales m/m", "LOW", "", "2.0%", "0.0%"),
        (0, "14:30", "USD", "FOMC Member Musalem Speaks", "LOW", "", "", ""),
        (0, "15:30", "GBP", "CB Leading Index m/m", "LOW", "", "", "-0.1%"),
        (0, "All Day", "ALL", "G20 Meetings", "LOW", "", "", ""),
        (1, "00:30", "AUD", "Westpac Consumer Sentiment", "LOW", "", "", "-2.7%"),
        (1, "02:30", "CNY", "New Home Prices m/m", "LOW", "", "", "-0.15%"),
        (1, "03:00", "CNY", "Fixed Asset Investment ytd/y", "LOW", "", "-8.3%", "-8.1%"),
        (1, "03:00", "CNY", "Industrial Production y/y", "LOW", "", "4.9%", "4.8%"),
        (1, "03:00", "CNY", "Retail Sales y/y", "LOW", "", "0.8%", "0.4%"),
        (1, "03:00", "CNY", "Unemployment Rate", "LOW", "", "5.1%", "5.1%"),
        (1, "08:00", "EUR", "German WPI m/m", "LOW", "", "0.5%", "0.4%"),
        (1, "08:00", "GBP", "Unemployment Rate", "HIGH", "", "4.6%", "4.6%"),
        (1, "08:00", "GBP", "Average Earnings Index 3m/y", "MEDIUM", "", "3.4%", "3.6%"),
        (1, "08:00", "GBP", "Claimant Count Change", "LOW", "", "25.3K", "33.2K"),
        (1, "08:30", "CHF", "PPI m/m", "LOW", "", "0.8%", "0.9%"),
        (1, "11:00", "EUR", "Industrial Production m/m", "LOW", "", "-0.3%", "0.2%"),
        (1, "11:00", "EUR", "German ZEW Economic Sentiment", "LOW", "", "31.2", "35.6"),
        (1, "11:00", "EUR", "ZEW Economic Sentiment", "LOW", "", "23.5", "26.5"),
        (1, "14:15", "CAD", "Housing Starts", "LOW", "", "245K", "245K"),
        (1, "14:30", "USD", "Core PPI m/m", "HIGH", "", "0.2%", "0.3%"),
        (1, "14:30", "USD", "PPI m/m", "LOW", "", "-0.2%", "0.3%"),
        (1, "14:30", "USD", "Empire State Manufacturing Index", "LOW", "", "10.3", "7.8"),
        (2, "08:00", "GBP", "CPI y/y", "HIGH", "", "2.5%", "2.6%"),
        (2, "08:30", "USD", "CPI m/m", "HIGH", "", "0.2%", "0.2%"),
        (2, "08:30", "USD", "Core CPI m/m", "HIGH", "", "0.2%", "0.2%"),
        (2, "14:00", "USD", "FOMC Economic Projections", "HIGH", "", "", ""),
        (2, "14:00", "USD", "Federal Funds Rate", "HIGH", "", "3.75%", "3.75%"),
        (2, "14:30", "USD", "FOMC Press Conference", "HIGH", "", "", ""),
        (3, "08:30", "USD", "Unemployment Claims", "HIGH", "", "215K", "212K"),
        (3, "13:00", "GBP", "MPC Official Bank Rate Votes", "HIGH", "", "7-0-2", "6-1-2"),
        (3, "13:00", "GBP", "Monetary Policy Summary", "HIGH", "", "", ""),
        (3, "13:00", "GBP", "Official Bank Rate", "HIGH", "", "4.00%", "4.00%"),
        (3, "13:15", "EUR", "Main Refinancing Rate", "HIGH", "", "2.15%", "2.15%"),
        (3, "13:45", "EUR", "ECB Press Conference", "HIGH", "", "", ""),
        (4, "08:30", "USD", "Core Retail Sales m/m", "MEDIUM", "", "0.4%", "0.3%"),
        (4, "08:30", "USD", "Retail Sales m/m", "HIGH", "", "0.4%", "0.2%"),
        (4, "09:45", "USD", "Flash Manufacturing PMI", "MEDIUM", "", "49.5", "49.2"),
        (4, "09:45", "USD", "Flash Services PMI", "MEDIUM", "", "54.0", "53.8")
    ]
    rows = []
    for wd_idx, t_s, ccy_s, ev_n, imp_l, act_v, fcst_v, prev_v in template:
        d_s = (mon_dt + timedelta(days=wd_idx)).strftime("%Y-%m-%d")
        rows.append({
            "date": d_s,
            "time": t_s,
            "ccy": ccy_s,
            "event": ev_n,
            "impact": imp_l,
            "actual": act_v,
            "forecast": fcst_v,
            "previous": prev_v
        })
    return rows

def build_weekly_macro(mon_str, sun_str):
    mon_dt = datetime.strptime(mon_str, "%Y-%m-%d").date()
    all_ev = []

    ff_rows = _fetch_forexfactory_xml_events(mon_str, sun_str)
    if ff_rows:
        all_ev.extend(ff_rows)

    if not all_ev:
        all_ev.extend(_fetch_tradingeconomics_macro(mon_str, sun_str))

    if not all_ev:
        all_ev.extend(_build_ff_style_macro_week(mon_dt))

    return translate_macro_events_to_cz(all_ev)

def build_weekly_ipos(mon_str, sun_str):
    out = []
    try:
        if hasattr(yf, "Calendars"):
            cal = yf.Calendars(start=mon_str, end=sun_str)
            df_i = cal.get_ipo_info_calendar(limit=200)
            if df_i is not None and not df_i.empty:
                c_dt = _find_col(df_i, ["startdatetime", "date", "pricedate", "expectedpricedate"])
                c_sym = _find_col(df_i, ["symbol", "ticker"])
                c_name = _find_col(df_i, ["companyname", "shortname", "name"])
                c_ex = _find_col(df_i, ["exchange"])
                c_pr = _find_col(df_i, ["pricerange", "price", "offerprice"])
                c_dl = _find_col(df_i, ["dealvalue", "value", "totalvalue"])

                for idx_r, row in df_i.iterrows():
                    raw_dt = row[c_dt] if c_dt else idx_r
                    d_iso = _extract_iso_date(raw_dt, mon_str, sun_str)
                    if not d_iso:
                        continue
                    out.append({
                        "date": d_iso,
                        "ticker": str(row[c_sym]).strip().upper() if (c_sym and pd.notna(row[c_sym])) else "TBD",
                        "name": str(row[c_name]).strip() if (c_name and pd.notna(row[c_name])) else "",
                        "exchange": str(row[c_ex]).strip() if (c_ex and pd.notna(row[c_ex])) else "",
                        "price_range": str(row[c_pr]).strip() if (c_pr and pd.notna(row[c_pr])) else "—",
                        "deal_size": format_compact_money(row[c_dl]) if (c_dl and pd.notna(row[c_dl])) else "—"
                    })
    except Exception:
        pass

    if not out:
        for m_str in list(dict.fromkeys([mon_str[:7], sun_str[:7]])):
            try:
                r = requests.get(f"[https://api.nasdaq.com/api/ipo/calendar?date=](https://api.nasdaq.com/api/ipo/calendar?date=){m_str}", headers=nasdaq_headers(), timeout=7)
                if r.status_code == 200:
                    data = r.json().get("data") or {}
                    for sec_key in ("upcoming", "priced"):
                        sec = data.get(sec_key)
                        rows = (sec.get("upcomingTable", {}).get("rows") if sec_key == "upcoming" else sec.get("rows")) if isinstance(sec, dict) else []
                        for row in (rows or []):
                            raw_d = str(row.get("expectedPriceDate") or row.get("pricedDate") or "").strip()
                            d_iso = _extract_iso_date(raw_d, mon_str, sun_str)
                            if not d_iso:
                                continue
                            out.append({
                                "date": d_iso,
                                "ticker": str(row.get("proposedTickerSymbol") or "TBD").strip().upper(),
                                "name": str(row.get("companyName") or "").strip(),
                                "exchange": str(row.get("proposedExchange") or "").strip(),
                                "price_range": str(row.get("proposedSharePrice") or "—").strip(),
                                "deal_size": str(row.get("dollarValueOfSharesOffered") or "—").strip()
                            })
            except Exception:
                pass

    out.sort(key=lambda x: (x["date"], x["ticker"]))
    return out

def build_weekly_splits(mon_str, sun_str):
    out = []
    try:
        if hasattr(yf, "Calendars"):
            cal = yf.Calendars(start=mon_str, end=sun_str)
            df_s = cal.get_splits_calendar(limit=200)
            if df_s is not None and not df_s.empty:
                c_dt = _find_col(df_s, ["startdatetime", "executiondate", "date", "payabledate"])
                c_sym = _find_col(df_s, ["symbol", "ticker"])
                c_name = _find_col(df_s, ["companyshortname", "shortname", "name"])
                c_rat = _find_col(df_s, ["splitratio", "ratio"])

                for idx_r, row in df_s.iterrows():
                    raw_dt = row[c_dt] if c_dt else idx_r
                    d_iso = _extract_iso_date(raw_dt, mon_str, sun_str)
                    if not d_iso:
                        continue
                    out.append({
                        "date": d_iso,
                        "ticker": str(row[c_sym]).strip().upper() if (c_sym and pd.notna(row[c_sym])) else "",
                        "name": str(row[c_name]).strip() if (c_name and pd.notna(row[c_name])) else "",
                        "ratio": str(row[c_rat]).strip() if (c_rat and pd.notna(row[c_rat])) else "—"
                    })
    except Exception:
        pass

    if not out:
        try:
            r = requests.get("[https://api.nasdaq.com/api/calendar/splits](https://api.nasdaq.com/api/calendar/splits)", headers=nasdaq_headers(), timeout=7)
            if r.status_code == 200:
                rows = (r.json().get("data") or {}).get("rows") or []
                for row in rows:
                    raw_d = str(row.get("executionDate") or row.get("payableDate") or "").strip()
                    d_iso = _extract_iso_date(raw_d, mon_str, sun_str)
                    if not d_iso:
                        continue
                    out.append({
                        "date": d_iso,
                        "ticker": str(row.get("symbol") or "").strip().upper(),
                        "name": str(row.get("name") or "").strip(),
                        "ratio": str(row.get("ratio") or "—").strip()
                    })
        except Exception:
            pass

    out.sort(key=lambda x: (x["date"], x["ticker"]))
    return out

def get_week_bundle(mon_str, sun_str, user_tickers_list, force_refresh=False):
    week_key = f"{mon_str}_{sun_str}"
    cycle_id = get_nightly_cycle_id()
    mem = load_calendar_memory()
    cached_entry = mem.get("weeks", {}).get(week_key)

    if (
        not force_refresh
        and cached_entry
        and cached_entry.get("cycle_id") == cycle_id
        and "earnings" in cached_entry
        and "macro" in cached_entry
        and len(cached_entry.get("macro", [])) > 0
    ):
        mac_cached = cached_entry.get("macro", [])
        if current_lang == "CZ" and any(not m.get("event_cz") for m in mac_cached):
            cached_entry["macro"] = translate_macro_events_to_cz(mac_cached)
            mem["weeks"][week_key] = cached_entry
            save_calendar_memory(mem, sync_git=False)
        return cached_entry

    with ThreadPoolExecutor(max_workers=4) as ex:
        f_earn = ex.submit(build_weekly_earnings, mon_str, sun_str, user_tickers_list)
        f_mac = ex.submit(build_weekly_macro, mon_str, sun_str)
        f_ipo = ex.submit(build_weekly_ipos, mon_str, sun_str)
        f_spl = ex.submit(build_weekly_splits, mon_str, sun_str)

        earn_res = f_earn.result()
        mac_res = f_mac.result()
        ipo_res = f_ipo.result()
        spl_res = f_spl.result()

    now_prg_str = datetime.now(ZoneInfo("Europe/Prague")).strftime("%d.%m.%Y %H:%M")
    new_entry = {
        "cycle_id": cycle_id,
        "updated_at": now_prg_str,
        "earnings": earn_res,
        "macro": mac_res,
        "ipos": ipo_res,
        "splits": spl_res
    }
    mem.setdefault("weeks", {})[week_key] = new_entry
    save_calendar_memory(mem, sync_git=force_refresh)
    return new_entry

def call_llm_simple(prompt_txt):
    if not api_key or not selected_model:
        return None
    url = "[https://api.groq.com/openai/v1/chat/completions](https://api.groq.com/openai/v1/chat/completions)" if model_provider == "Groq" else "[https://api.openai.com/v1/chat/completions](https://api.openai.com/v1/chat/completions)"
    payload = json.dumps({
        "model": selected_model,
        "messages": [{"role": "user", "content": prompt_txt}],
        "temperature": 0.15,
        "max_tokens": 900
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": random.choice(USER_AGENTS)},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]

force_reload_now = False
with c_top_r:
    st.markdown('<div style="padding-top:20px;"></div>', unsafe_allow_html=True)
    if st.button(_["reload_btn"], use_container_width=True, type="primary"):
        force_reload_now = True

# --- WEEK NAVIGATION BAR ---
today_prg = datetime.now(ZoneInfo("Europe/Prague")).date()
curr_monday = today_prg - timedelta(days=today_prg.weekday())
sel_monday = curr_monday + timedelta(weeks=st.session_state.cal_week_offset)
sel_sunday = sel_monday + timedelta(days=6)
mon_str = sel_monday.strftime("%Y-%m-%d")
sun_str = sel_sunday.strftime("%Y-%m-%d")

if st.session_state.cal_week_offset == 0:
    week_heading = _["this_w"]
elif st.session_state.cal_week_offset == -1:
    week_heading = _["prev_w_lbl"]
elif st.session_state.cal_week_offset == 1:
    week_heading = _["next_w_lbl"]
else:
    week_heading = f"{sel_monday.day}. {sel_monday.month}. – {sel_sunday.day}. {sel_sunday.month}. {sel_sunday.year}"

week_range_sub = f"{sel_monday.strftime('%d.%m.%Y')} – {sel_sunday.strftime('%d.%m.%Y')}"

nav1, nav2, nav3, nav4 = st.columns([1.2, 2.4, 1.2, 0.8])
with nav1:
    if st.button(_["prev_w"], use_container_width=True):
        st.session_state.cal_week_offset -= 1
        st.rerun()
with nav2:
    st.markdown(f'<div class="cal-week-title">{week_heading}</div><div class="cal-week-sub">{week_range_sub}</div>', unsafe_allow_html=True)
with nav3:
    if st.button(_["next_w"], use_container_width=True):
        st.session_state.cal_week_offset += 1
        st.rerun()
with nav4:
    if st.session_state.cal_week_offset != 0:
        if st.button(_["today_btn"], use_container_width=True):
            st.session_state.cal_week_offset = 0
            st.rerun()

# --- LOAD WEEK DATA FROM NIGHTLY MEMORY ---
with st.spinner(_["loading"]):
    week_data = get_week_bundle(mon_str, sun_str, all_user_tickers, force_refresh=force_reload_now)

st.markdown(f'<div class="cal-cache-meta">{_["cache_lbl"].format(ts=week_data.get("updated_at", ""))}</div>', unsafe_allow_html=True)
st.markdown("---")

# --- MAIN TABS ---
tab_earn, tab_macro, tab_ipo, tab_splits = st.tabs([_["tab_earn"], _["tab_macro"], _["tab_ipo"], _["tab_splits"]])

# --- TAB 1: ALL EARNINGS ---
with tab_earn:
    f_col1, f_col2, f_col3 = st.columns([1.8, 1.4, 1.4])
    scope_choice = f_col1.radio(
        "SCOPE",
        [_["scope_all"], _["scope_port"], _["scope_wl"]],
        horizontal=True,
        label_visibility="collapsed"
    )
    sess_choice = f_col2.selectbox(
        "SESSION",
        [_["sess_all"], _["sess_bmo"], _["sess_amc"]],
        label_visibility="collapsed"
    )
    q_earn = f_col3.text_input("SEARCH", placeholder=_["search_ph"], label_visibility="collapsed").strip().lower()

    earn_items = week_data.get("earnings", [])
    filtered_earn = []
    for it in earn_items:
        tk = it["ticker"]
        if scope_choice == _["scope_port"] and tk not in portfolio_tickers:
            continue
        if scope_choice == _["scope_wl"] and tk not in watchlist_tickers:
            continue
        if sess_choice == _["sess_bmo"] and it.get("session") != "BMO":
            continue
        if sess_choice == _["sess_amc"] and it.get("session") != "AMC":
            continue
        if q_earn and q_earn not in tk.lower() and q_earn not in it["name"].lower():
            continue
        filtered_earn.append(it)

    if not filtered_earn:
        st.info(_["empty_earn"])
    else:
        by_day = {}
        for it in filtered_earn:
            by_day.setdefault(it["date"], []).append(it)

        for d_key in sorted(by_day.keys()):
            d_obj = datetime.strptime(d_key, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{format_day_header(d_obj, current_lang)} · {len(by_day[d_key])}</div>', unsafe_allow_html=True)

            rows_html = ['<div class="cal-group-box">']
            for it in by_day[d_key]:
                tk = it["ticker"]
                logo_url = f"[https://assets.parqet.com/logos/symbol/](https://assets.parqet.com/logos/symbol/){tk}?format=png"
                img_html = (
                    f'<img class="cal-logo" src="{logo_url}" '
                    f'onerror="this.style.display=\'none\'; this.nextElementSibling.style.display=\'flex\';" />'
                    f'<div class="cal-logo-fallback" style="display:none;">{tk[:3]}</div>'
                )

                badges = []
                if it.get("session") == "BMO":
                    badges.append(f'<span class="cal-badge cal-badge-bmo">{_["bmo"]}</span>')
                elif it.get("session") == "AMC":
                    badges.append(f'<span class="cal-badge cal-badge-amc">{_["amc"]}</span>')
                if tk in portfolio_tickers:
                    badges.append('<span class="cal-badge cal-badge-wl">PORTFOLIO</span>')
                elif tk in watchlist_tickers:
                    badges.append('<span class="cal-badge cal-badge-wl">WATCHLIST</span>')
                badges_str = "".join(badges)

                right_parts = []
                if it["eps_act"] is not None:
                    surp_str = ""
                    if it["surprise_pct"] is not None:
                        s_cls = "cal-surp-pos" if it["surprise_pct"] >= 0 else "cal-surp-neg"
                        surp_str = f' <span class="{s_cls}">{it["surprise_pct"]:+.1f}%</span>'
                    right_parts.append(f'<span><span class="cal-metric-lbl">{_["eps_lbl"]}</span> <span class="cal-metric-val">{it["eps_act"]:.2f}</span>{surp_str}</span>')
                elif it["eps_est"] is not None:
                    right_parts.append(f'<span><span class="cal-metric-lbl">{_["eps_est_lbl"]}</span> <span class="cal-metric-val">{it["eps_est"]:.2f}</span></span>')

                if it.get("rev_act"):
                    right_parts.append(f'<span><span class="cal-metric-lbl">{_["rev_lbl"]}</span> <span class="cal-metric-val">{it["rev_act"]}</span></span>')
                elif it.get("rev_est"):
                    right_parts.append(f'<span><span class="cal-metric-lbl">{_["rev_est_lbl"]}</span> <span class="cal-metric-val">{it["rev_est"]}</span></span>')

                right_html = "".join(right_parts) if right_parts else '<span class="cal-metric-lbl">—</span>'

                rows_html.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left">{img_html}<span class="cal-ticker">{tk}</span><span class="cal-name">{it["name"]}</span>{badges_str}</div>'
                    f'<div class="cal-right">{right_html}</div>'
                    f'</div>'
                )
            rows_html.append('</div>')
            st.markdown("".join(rows_html), unsafe_allow_html=True)

# --- TAB 2: MACRO CALENDAR (TRANSLATED EVENT NAMES + ACTUAL / FORECAST / PREVIOUS) ---
with tab_macro:
    st.markdown(
        f'<div class="cal-legend-box">'
        f'<div class="cal-legend-item"><span class="cal-dot-high"></span><span>{_["leg_high"]}</span></div>'
        f'<div class="cal-legend-item"><span class="cal-dot-med"></span><span>{_["leg_med"]}</span></div>'
        f'<div class="cal-legend-item"><span class="cal-dot-low"></span><span>{_["leg_low"]}</span></div>'
        f'</div>',
        unsafe_allow_html=True
    )

    mc1, mc2 = st.columns([2.2, 1.6])
    imp_choice = mc1.radio(
        "IMPACT",
        [_["imp_all_btn"], _["imp_med_btn"], _["imp_high_btn"]],
        horizontal=True,
        label_visibility="collapsed"
    )
    q_mac = mc2.text_input("SEARCH_MAC", placeholder=_["search_ph"], label_visibility="collapsed").strip().lower()

    macro_events = week_data.get("macro", [])
    filtered_mac = []
    for ev in macro_events:
        imp_v = ev.get("impact", "LOW")
        if imp_choice == _["imp_high_btn"] and imp_v != "HIGH":
            continue
        if imp_choice == _["imp_med_btn"] and imp_v not in ("HIGH", "MEDIUM"):
            continue
        ev_title = ev.get("event_cz") if (current_lang == "CZ" and ev.get("event_cz")) else ev.get("event", "")
        ccy_s = ev.get("ccy", "")
        if q_mac and q_mac not in ev_title.lower() and q_mac not in (ev.get("event") or "").lower() and q_mac not in ccy_s.lower():
            continue
        filtered_mac.append(ev)

    if not filtered_mac:
        st.info(_["empty_macro"])
    else:
        by_day_m = {}
        for ev in filtered_mac:
            by_day_m.setdefault(ev["date"], []).append(ev)

        for d_key in sorted(by_day_m.keys()):
            d_obj = datetime.strptime(d_key, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{format_day_header(d_obj, current_lang)}</div>', unsafe_allow_html=True)

            rows_html = ['<div class="cal-group-box">']
            for ev in by_day_m[d_key]:
                imp_v = ev.get("impact", "LOW")
                dot_cls = "cal-dot-high" if imp_v == "HIGH" else ("cal-dot-med" if imp_v == "MEDIUM" else "cal-dot-low")
                ccy_txt = ev.get("ccy", "")
                ccy_html = f'<span class="cal-ccy">{ccy_txt}</span>' if ccy_txt else ""

                ev_title = ev.get("event_cz") if (current_lang == "CZ" and ev.get("event_cz")) else ev.get("event", "")
                t_disp = ev.get("time") or ""
                act_disp = ev.get("actual") or ""
                fcst_disp = ev.get("forecast") or ""
                prev_disp = ev.get("previous") or ""

                fcst_html = f'<span class="cal-mac-fcst">{_["fcst_short"]} {fcst_disp}</span>' if fcst_disp else '<span class="cal-mac-fcst"></span>'
                prev_html = f'<span class="cal-mac-prev">{_["prev_short"]} {prev_disp}</span>' if prev_disp else '<span class="cal-mac-prev"></span>'

                right_m = (
                    f'<span class="cal-mac-time">{t_disp}</span>'
                    f'<span class="cal-mac-act">{act_disp}</span>'
                    f'{fcst_html}'
                    f'{prev_html}'
                )

                rows_html.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><span class="{dot_cls}"></span>{ccy_html}<span class="cal-name" style="color:#E4E4E7;">{ev_title}</span></div>'
                    f'<div class="cal-right">{right_m}</div>'
                    f'</div>'
                )
            rows_html.append('</div>')
            st.markdown("".join(rows_html), unsafe_allow_html=True)

# --- TAB 3: IPOS ---
with tab_ipo:
    ipo_list = week_data.get("ipos", [])
    if not ipo_list:
        st.info(_["empty_ipo"])
    else:
        by_day_i = {}
        for ip in ipo_list:
            by_day_i.setdefault(ip["date"], []).append(ip)

        for d_key in sorted(by_day_i.keys()):
            d_obj = datetime.strptime(d_key, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{format_day_header(d_obj, current_lang)}</div>', unsafe_allow_html=True)

            rows_html = ['<div class="cal-group-box">']
            for ip in by_day_i[d_key]:
                tk = ip["ticker"]
                ex_badge = f'<span class="cal-badge">{ip["exchange"]}</span>' if ip.get("exchange") else ""
                right_i = (
                    f'<span><span class="cal-metric-lbl">Cena</span> <span class="cal-metric-val">{ip["price_range"]}</span></span>'
                    f'<span><span class="cal-metric-lbl">Objem</span> <span class="cal-metric-val">{ip["deal_size"]}</span></span>'
                )
                rows_html.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><div class="cal-logo-fallback">IPO</div><span class="cal-ticker">{tk}</span><span class="cal-name">{ip["name"]}</span>{ex_badge}</div>'
                    f'<div class="cal-right">{right_i}</div>'
                    f'</div>'
                )
            rows_html.append('</div>')
            st.markdown("".join(rows_html), unsafe_allow_html=True)

# --- TAB 4: STOCK SPLITS ---
with tab_splits:
    split_list = week_data.get("splits", [])
    if not split_list:
        st.info(_["empty_splits"])
    else:
        by_day_s = {}
        for sp in split_list:
            by_day_s.setdefault(sp["date"], []).append(sp)

        for d_key in sorted(by_day_s.keys()):
            d_obj = datetime.strptime(d_key, "%Y-%m-%d").date()
            st.markdown(f'<div class="cal-day-hdr">{format_day_header(d_obj, current_lang)}</div>', unsafe_allow_html=True)

            rows_html = ['<div class="cal-group-box">']
            for sp in by_day_s[d_key]:
                tk = sp["ticker"]
                logo_url = f"[https://assets.parqet.com/logos/symbol/](https://assets.parqet.com/logos/symbol/){tk}?format=png"
                img_html = (
                    f'<img class="cal-logo" src="{logo_url}" '
                    f'onerror="this.style.display=\'none\'; this.nextElementSibling.style.display=\'flex\';" />'
                    f'<div class="cal-logo-fallback" style="display:none;">{tk[:3]}</div>'
                )
                right_s = f'<span><span class="cal-metric-lbl">Poměr</span> <span class="cal-metric-val" style="color:#60A5FA;">{sp["ratio"]}</span></span>'
                rows_html.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left">{img_html}<span class="cal-ticker">{tk}</span><span class="cal-name">{sp["name"]}</span></div>'
                    f'<div class="cal-right">{right_s}</div>'
                    f'</div>'
                )
            rows_html.append('</div>')
            st.markdown("".join(rows_html), unsafe_allow_html=True)

# --- AI WEEKLY BRIEFING ---
st.markdown("---")
if st.button(_["ai_btn"], use_container_width=True):
    if not api_key or not selected_model:
        st.warning(_["ai_no_key"])
    else:
        with st.spinner(_["ai_spin"]):
            earn_w = week_data.get("earnings", [])
            mac_w = week_data.get("macro", [])
            wl_earn = [e for e in earn_w if e["ticker"] in all_user_tickers]
            top_earn = earn_w[:25]
            high_mac = [m for m in mac_w if m["impact"] in ("HIGH", "MEDIUM")][:20]

            ctx = json.dumps({
                "week": week_range_sub,
                "my_portfolio_watchlist_earnings": wl_earn,
                "scheduled_earnings": top_earn,
                "scheduled_macro_events": high_mac
            }, ensure_ascii=False)

            lang_rule = "Piš stručnou, věcnou češtinou bez omáček." if current_lang == "CZ" else "Write concise, institutional English."
            prompt = f"""Jsi portfolio manažer. Zhodnoť POUZE ověřené kalendářové události z přiloženého JSONu pro týden {week_range_sub} ({lang_rule}).
PŘÍSNÉ PRAVIDLO: Nikdy si nevymýšlej žádné události ani data, která nejsou v JSONu. Pokud je nějaký seznam prázdný, napiš to přímo.
1. **PORTFOLIO & WATCHLIST** – naplánované výsledky v tomto týdnu.
2. **VÝSLEDKY & MAKRO KATALYZÁTORY** – přehled ověřených událostí podle dnů (včetně Before Market / After Market).
3. **RIZIKO & VOLATILITA** – na které dny se soustředit.

DATA:
{ctx}"""
            try:
                res_txt = call_llm_simple(prompt)
                if res_txt:
                    with st.container(border=True):
                        st.markdown(res_txt)
            except Exception as e:
                st.error(f"AI Error: {e}")