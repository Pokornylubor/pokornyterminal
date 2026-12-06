import streamlit as st
import pandas as pd
import yfinance as yf
import os
import sys
import json
import math
import random
import calendar
import requests
import subprocess
import urllib.request
import urllib.error
import plotly.graph_objects as go
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | MACRO", layout="wide", initial_sidebar_state="collapsed")

aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
MACRO_ARCHIVE_FILE = os.path.join(hlavni_slozka, "macro_ai_archive.json")

import menu
menu.vykresli_menu()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0"
]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
.mac-sec-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 18px 0 10px 0;
}
.mac-memo-meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid #1F2227;
}
</style>
""", unsafe_allow_html=True)

# --- BYPASS YAHOO BLOCKING ---
session = requests.Session()
session.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'

current_lang = st.session_state.get("lang", "CZ")

# --- DICTIONARY ---
t = {
    "CZ": {
        "title": "MAKROEKONOMICKÝ PANEL & RIZIKA",
        "desc": "SLEDOVÁNÍ VÝNOSOVÉ KŘIVKY, INDEXŮ, VOLATILITY, FEDWATCH, LIKVIDITY A AI MAKRO SYNTÉZY.",
        "tab_dash": "MAKRO DASHBOARD",
        "tab_analysis": "ANALÝZA & SROVNÁNÍ",
        "tab_fed": "FEDWATCH TOOL",
        "tab_ai": "AI MAKRO ROZBOR",
        "h_eval": "Vyhodnocení tržního prostředí",
        "eval_yc": "Výnosová křivka",
        "eval_yc_inv": "INVERZE (10Y < 3M). Úvěrový trh pod tlakem. Historický signál recese.",
        "eval_yc_norm": "NORMÁLNÍ (10Y > 3M). Trh oceňuje budoucí růst.",
        "eval_fng": "Market Sentiment (Fear & Greed)",
        "eval_dxy": "Síla USD (DXY)",
        "eval_dxy_ext": "Extrémně silný dolar (>= 105). Výrazný protivítr pro likviditu, akcie a komodity.",
        "eval_dxy_high": "Silný dolar (102–105). Tlak na nadnárodní zisky a komodity.",
        "eval_dxy_neut": "Neutrální pásmo (98–102). Vyvážený dolar bez extrémního tlaku na trhy.",
        "eval_dxy_low": "Slabší dolar (< 98). Podporuje ceny komodit, likviditu a zámořské zisky.",
        "dxy_tr_up": "Trend: Růstový (nad SMA 50 i 200)",
        "dxy_tr_dn": "Trend: Klesající (pod SMA 50 i 200)",
        "dxy_tr_mix": "Trend: Smíšený / Konsolidace",
        "metrics_h1": "Dluhopisový trh & FED",
        "metrics_h2": "Akciové indexy",
        "metrics_h3": "Riziko, Komodity & Likvidita",
        "m_10y": "10Y Treasury",
        "m_30y": "30Y Treasury",
        "m_3m": "3M T-Bill",
        "m_fed": "Implikovaná sazba FEDu",
        "m_sp500": "S&P 500",
        "m_nasdaq": "NASDAQ",
        "m_rsp": "RSP",
        "m_rut": "Russell 2000",
        "m_vix": "VIX",
        "m_dxy": "DXY",
        "m_wti": "Ropa WTI",
        "m_brent": "Ropa Brent",
        "m_gold": "Zlato",
        "m_btc": "Bitcoin",
        "perf_header": "DETAILNÍ PROFIL AKTIVA",
        "perf_sel": "Vyberte instrument:",
        "perf_mat": "Výkonnostní matice",
        "p_1w": "1 Týden",
        "p_1m": "1 Měsíc",
        "p_ytd": "YTD",
        "p_1y": "1 Rok",
        "p_3y": "3 Roky",
        "p_5y": "5 Let",
        "comp_header": "RELATIVNÍ SROVNÁNÍ",
        "comp_sel": "Vyberte aktiva k porovnání:",
        "comp_period": "Časový horizont:",
        "loading": "Načítání makroekonomických dat...",
        "fed_title": "Pravděpodobnost cílové sazby (CME FedWatch Model)",
        "fed_sel_mtg": "Zasedání FOMC:",
        "fed_next": "Zasedání FOMC:",
        "fed_days": "Zbývá dní:",
        "fed_contract": "Kontrakt",
        "fed_price": "Cena kontraktu",
        "fed_vol": "Objem (Prior Vol)",
        "fed_ease": "SNÍŽENÍ (EASE)",
        "fed_hold": "BEZE ZMĚNY",
        "fed_hike": "ZVÝŠENÍ (HIKE)",
        "fed_y": "Pravděpodobnost (%)",
        "fed_x": "Cílová sazba (v bps)",
        "f_tgt": "CÍLOVÁ SAZBA (BPS)",
        "f_now": "NYNÍ",
        "f_1d": "1 DEN",
        "f_1w": "1 TÝDEN",
        "f_1m": "1 MĚSÍC",
        "fed_curr_lbl": "Aktuální cílové pásmo je",
        "fed_curr_tbl": " (Aktuální)",
        "fed_err": "Nepodařilo se stáhnout měsíční Fed Funds futures kontrakty z CBOT.",
        "chart_yc": "Spread výnosové křivky (10Y minus 3M)",
        "chart_vix": "Index strachu (VIX)",
        "sys_risk": "Systémová rizika",
        "ai_no_key": "Pro AI analýzu nastavte GROQ_API_KEY v Secrets a vyberte model v Nastavení.",
        "ai_gen_btn": "Vygenerovat AI makroekonomický & FedWatch rozbor",
        "ai_spin": "AI syntetizuje výnosovou křivku, FedWatch, VIX, DXY, indexy a sentiment...",
        "ai_save": "Uložit do macro_ai_archive.json (GitHub)",
        "ai_saved_ok": "Makro rozbor uložen do archivu a synchronizován na GitHub.",
        "ai_already_saved": "Tento makro rozbor je již uložený.",
        "ai_hide": "Skrýt rozbor",
        "ai_saved_list": "ULOŽENÉ MAKRO AI ROZBORY",
        "ai_load": "Načíst",
        "ai_del": "Smazat",
        "ai_chat_h": "KONZULTACE S AI NAD MAKRO DATY",
        "ai_chat_ph": "Zeptejte se na výnosovou křivku, sazby Fedu, rotaci do RSP/RUT nebo rizika...",
        "ai_clr_chat": "Nový chat",
        "help_title": "NÁPOVĚDA",
        "help_text": """
**1. Výnosová křivka (Spread 10Y - 3M)**
Základní ukazatel zdraví ekonomiky. Výnos krátkodobých dluhopisů vyšší než 10Y znamená inverzi.

**2. Očekávání sazeb FEDu (CME Metodika)**
Pravděpodobnosti vypočítané přímo z měsíčních 30-Day Fed Funds futures kontraktů na CBOT (`ZQ*.CBT`) s využitím oficiální EFFR z NY Fed, kotevních měsíců bez FOMC a konvoluce pravděpodobnostního stromu.

**3. Fear & Greed Index**
Agregovaný sentiment trhu. <25: Extreme Fear (příležitost k akumulaci). >75: Extreme Greed (zvýšené riziko korekce).

**4. DXY (Dolarový index)**
Síla USD. <98 slabý dolar, 98–102 neutrální, 102–105 silný dolar (tlak na komodity), >=105 extrémní síla.

**5. S&P 500 vs. RSP (Equal Weight)**
Pokud S&P roste a RSP klesá, trh je tažen úzkou skupinou firem.
        """
    },
    "EN": {
        "title": "MACROECONOMIC DASHBOARD & RISK",
        "desc": "TRACKING YIELD CURVE, INDICES, VOLATILITY, FEDWATCH, LIQUIDITY & AI MACRO SYNTHESIS.",
        "tab_dash": "MACRO DASHBOARD",
        "tab_analysis": "DEEP ANALYSIS & COMPARISON",
        "tab_fed": "FEDWATCH TOOL",
        "tab_ai": "AI MACRO BRIEF",
        "h_eval": "Market Environment Evaluation",
        "eval_yc": "Yield Curve",
        "eval_yc_inv": "INVERTED (10Y < 3M). Credit market under pressure. Recession signal.",
        "eval_yc_norm": "NORMAL (10Y > 3M). Market pricing in future growth.",
        "eval_fng": "Market Sentiment (Fear & Greed)",
        "eval_dxy": "USD Strength (DXY)",
        "eval_dxy_ext": "Extremely strong dollar (>= 105). Heavy headwind for liquidity, equities & commodities.",
        "eval_dxy_high": "Strong dollar (102–105). Headwind for multinationals and commodities.",
        "eval_dxy_neut": "Neutral range (98–102). Balanced USD without extreme market pressure.",
        "eval_dxy_low": "Weaker dollar (< 98). Supports commodities, liquidity, and overseas earnings.",
        "dxy_tr_up": "Trend: Uptrend (above SMA 50 & 200)",
        "dxy_tr_dn": "Trend: Downtrend (below SMA 50 & 200)",
        "dxy_tr_mix": "Trend: Mixed / Consolidation",
        "metrics_h1": "Bond Market & FED",
        "metrics_h2": "Equity Indices",
        "metrics_h3": "Risk, Commodities & Liquidity",
        "m_10y": "10Y Treasury",
        "m_30y": "30Y Treasury",
        "m_3m": "3M T-Bill",
        "m_fed": "Implied FED Rate",
        "m_sp500": "S&P 500",
        "m_nasdaq": "NASDAQ",
        "m_rsp": "RSP",
        "m_rut": "Russell 2000",
        "m_vix": "VIX",
        "m_dxy": "DXY",
        "m_wti": "WTI Crude",
        "m_brent": "Brent Crude",
        "m_gold": "Gold",
        "m_btc": "Bitcoin",
        "perf_header": "ASSET PROFILE",
        "perf_sel": "Select instrument:",
        "perf_mat": "Performance Matrix",
        "p_1w": "1 Week",
        "p_1m": "1 Month",
        "p_ytd": "YTD",
        "p_1y": "1 Year",
        "p_3y": "3 Years",
        "p_5y": "5 Years",
        "comp_header": "RELATIVE COMPARISON",
        "comp_sel": "Select assets to compare:",
        "comp_period": "Time horizon:",
        "loading": "Loading macroeconomic data...",
        "fed_title": "Target Rate Probabilities (CME FedWatch Model)",
        "fed_sel_mtg": "FOMC Meeting:",
        "fed_next": "FOMC Meeting:",
        "fed_days": "Days remaining:",
        "fed_contract": "Contract",
        "fed_price": "Contract Price",
        "fed_vol": "Prior Volume",
        "fed_ease": "EASE",
        "fed_hold": "NO CHANGE",
        "fed_hike": "HIKE",
        "fed_y": "Probability (%)",
        "fed_x": "Target Rate (in bps)",
        "f_tgt": "TARGET RATE (BPS)",
        "f_now": "NOW",
        "f_1d": "1 DAY",
        "f_1w": "1 WEEK",
        "f_1m": "1 MONTH",
        "fed_curr_lbl": "Current target range is",
        "fed_curr_tbl": " (Current)",
        "fed_err": "Could not load monthly CBOT Fed Funds futures contracts.",
        "chart_yc": "Yield Curve Spread (10Y minus 3M)",
        "chart_vix": "VIX History",
        "sys_risk": "Systemic Risks",
        "ai_no_key": "Configure GROQ_API_KEY in Secrets and select a model in Settings.",
        "ai_gen_btn": "Generate AI Macro & FedWatch Synthesis",
        "ai_spin": "AI is synthesizing yield curve, FedWatch, VIX, DXY, indices & sentiment...",
        "ai_save": "Save to macro_ai_archive.json (GitHub)",
        "ai_saved_ok": "Macro brief saved to archive and synced to GitHub.",
        "ai_already_saved": "This macro brief is already saved.",
        "ai_hide": "Hide brief",
        "ai_saved_list": "SAVED MACRO AI BRIEFS",
        "ai_load": "Load",
        "ai_del": "Delete",
        "ai_chat_h": "AI CONSULTATION ON MACRO DATA",
        "ai_chat_ph": "Ask about yield curve, Fed rates, RSP/RUT breadth, or risks...",
        "ai_clr_chat": "Clear chat",
        "help_title": "GUIDE",
        "help_text": """
**1. Yield Curve (10Y - 3M Spread)**
Primary economic health indicator. 3M > 10Y implies inversion.

**2. FED Rate Expectations (CME Methodology)**
Implied probabilities calculated from monthly CBOT 30-Day Fed Funds futures (`ZQ*.CBT`) using official NY Fed EFFR, no-meeting anchor months, and multi-meeting binomial tree convolution.

**3. Fear & Greed Index**
Aggregated market sentiment. <25: Extreme Fear. >75: Extreme Greed.

**4. DXY (Dollar Index)**
USD strength. <98 weak, 98–102 neutral, 102–105 strong (pressures commodities), >=105 extreme strength.

**5. S&P 500 vs. RSP (Equal Weight)**
Divergence signals narrow market breadth.
        """
    }
}
_ = t.get(current_lang, t["CZ"])

st.title(_["title"])
st.caption(_["desc"])

with st.expander(_["help_title"]):
    st.markdown(_["help_text"])

st.markdown("---")

# --- GITHUB, SETTINGS & ARCHIVE HELPERS ---
def git_sync_file(file_path, commit_msg):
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

def load_settings():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f).get("settings", {})
        except Exception:
            pass
    return {}

def load_macro_archive():
    if os.path.exists(MACRO_ARCHIVE_FILE):
        try:
            with open(MACRO_ARCHIVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    return d
        except Exception:
            pass
    return []

def save_macro_archive(arch_list, commit_msg="Macro AI: Aktualizace archivu"):
    with open(MACRO_ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(arch_list, f, indent=4, ensure_ascii=False)
    git_sync_file(MACRO_ARCHIVE_FILE, commit_msg)

saved_settings = load_settings()
api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

for k, v in [("mac_ai_memo", None), ("mac_ai_saved_id", None), ("mac_ai_chat", [])]:
    if k not in st.session_state:
        st.session_state[k] = v

@st.cache_data(ttl=3600, show_spinner=False)
def get_groq_available_models(api_klic):
    try:
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_klic}", "User-Agent": random.choice(USER_AGENTS)}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            items = json.loads(resp.read().decode("utf-8")).get("data", [])
            skip = ("whisper", "tts", "guard", "prompt-guard", "orpheus")
            return [m["id"] for m in items if m.get("id") and not any(s in m["id"].lower() for s in skip)]
    except Exception:
        return []

def call_llm_api(messages, api_klic, provider, model_name, temperature=0.2, timeout=35, max_tokens=1800):
    url = "https://api.groq.com/openai/v1/chat/completions" if provider == "Groq" else "https://api.openai.com/v1/chat/completions"
    models_to_try = [model_name]
    if provider == "Groq":
        for m in get_groq_available_models(api_klic):
            if m not in models_to_try:
                models_to_try.append(m)

    last_err = ""
    for mdl in models_to_try:
        payload = json.dumps({
            "model": mdl,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload,
            headers={"Authorization": f"Bearer {api_klic}", "Content-Type": "application/json", "User-Agent": random.choice(USER_AGENTS)},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            err_txt = e.read().decode("utf-8", errors="ignore")[:250]
            last_err = f"HTTP {e.code}: {err_txt}"
            if e.code in (400, 404, 413, 429) and mdl != models_to_try[-1]:
                continue
            raise RuntimeError(last_err)
    raise RuntimeError(last_err)

MACRO_TICKERS = {
    "10Y": ("^TNX", _["m_10y"]),
    "30Y": ("^TYX", _["m_30y"]),
    "3M": ("^IRX", _["m_3m"]),
    "FED": ("ZQ=F", _["m_fed"]),
    "SP500": ("^GSPC", _["m_sp500"]),
    "NASDAQ": ("^IXIC", _["m_nasdaq"]),
    "RSP": ("RSP", _["m_rsp"]),
    "RUT": ("^RUT", _["m_rut"]),
    "VIX": ("^VIX", _["m_vix"]),
    "DXY": ("DX-Y.NYB", _["m_dxy"]),
    "WTI": ("CL=F", _["m_wti"]),
    "BRENT": ("BZ=F", _["m_brent"]),
    "GOLD": ("GC=F", _["m_gold"]),
    "BTC": ("BTC-USD", _["m_btc"])
}

RATES = ["10Y", "30Y", "3M", "FED"]

FOMC_DATES = [
    datetime(2026, 10, 28), datetime(2026, 12, 9),
    datetime(2027, 1, 27), datetime(2027, 3, 17),
    datetime(2027, 4, 28), datetime(2027, 6, 9),
    datetime(2027, 7, 28), datetime(2027, 9, 15),
    datetime(2027, 10, 27), datetime(2027, 12, 8)
]

FUTURES_MONTH_CODES = {
    1: "F", 2: "G", 3: "H", 4: "J", 5: "K", 6: "M",
    7: "N", 8: "Q", 9: "U", 10: "V", 11: "X", 12: "Z"
}

def zq_ticker_for(year, month):
    return f"ZQ{FUTURES_MONTH_CODES[month]}{str(year)[-2:]}.CBT"

def add_months(year, month, delta):
    total = year * 12 + (month - 1) + delta
    return total // 12, (total % 12) + 1

def safe_iloc(df, steps_back):
    if len(df) > steps_back:
        return float(df['Close'].iloc[-(steps_back+1)])
    return None

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_nyfed_effr():
    try:
        r = requests.get("https://markets.newyorkfed.org/api/rates/unsecured/effr/last/1.json", timeout=6)
        if r.status_code == 200:
            ref = r.json().get("refRates", [{}])[0]
            return float(ref.get("percentRate")), float(ref.get("targetRateFrom"))
    except Exception:
        pass
    return None, None

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_cme_fedwatch_data():
    today = datetime.now()
    future_meetings = [d for d in FOMC_DATES if d.date() >= today.date()]
    if not future_meetings:
        return None

    fomc_months = {(d.year, d.month) for d in FOMC_DATES}
    target_meetings = future_meetings[:6]

    months_needed = {(today.year, today.month)}
    for m_dt in target_meetings:
        months_needed.add((m_dt.year, m_dt.month))
        months_needed.add(add_months(m_dt.year, m_dt.month, -1))
        months_needed.add(add_months(m_dt.year, m_dt.month, 1))

    zq_hist = {}
    zq_meta = {}
    for (y, m) in sorted(months_needed):
        sym = zq_ticker_for(y, m)
        try:
            h = yf.Ticker(sym, session=session).history(period="3mo")
            if not h.empty:
                idx = h.index
                if idx.tz is not None:
                    idx = idx.tz_localize(None)
                h.index = idx.normalize()
                h = h[~h.index.duplicated(keep='last')].sort_index()
                zq_hist[(y, m)] = (100.0 - h['Close']).dropna()
                zq_meta[(y, m)] = {
                    "contract": sym,
                    "price": float(h['Close'].iloc[-1]),
                    "volume": int(h['Volume'].iloc[-1]) if 'Volume' in h.columns and pd.notna(h['Volume'].iloc[-1]) else 0
                }
        except Exception:
            pass

    if not zq_hist:
        return None

    ny_effr, ny_lower = fetch_nyfed_effr()

    curr_series = zq_hist.get((today.year, today.month))
    if curr_series is None or curr_series.empty:
        curr_series = zq_hist[sorted(zq_hist.keys())[0]]

    if ny_effr is not None and ny_lower is not None:
        effr_now = ny_effr
        curr_lower = ny_lower
    else:
        effr_now = float(curr_series.iloc[-1])
        curr_lower = round((effr_now - 0.125) / 0.25) * 0.25

    last_trade_dt = curr_series.index[-1]
    snap_targets = {
        "now": last_trade_dt,
        "1d": last_trade_dt - pd.Timedelta(days=1),
        "1w": last_trade_dt - pd.Timedelta(days=7),
        "1m": last_trade_dt - pd.Timedelta(days=30)
    }

    def get_rate_on_or_before(series, target_dt):
        if series is None or series.empty:
            return None, None
        sub = series[series.index <= target_dt]
        if not sub.empty:
            return float(sub.iloc[-1]), sub.index[-1]
        return float(series.iloc[0]), series.index[0]

    snap_actual_dates = {}
    for sk, t_dt in snap_targets.items():
        _, act_dt = get_rate_on_or_before(curr_series, t_dt)
        snap_actual_dates[sk] = act_dt.strftime("%d. %m. %Y") if act_dt is not None else ""

    snap_keys = ("now", "1d", "1w", "1m")
    prev_end_rate = {}
    prob_trees = {}
    for sk in snap_keys:
        if (today.year, today.month) not in fomc_months and (today.year, today.month) in zq_hist:
            base_r, _ = get_rate_on_or_before(zq_hist[(today.year, today.month)], snap_targets[sk])
            base_r = base_r if base_r is not None else effr_now
        else:
            base_r = effr_now
        prev_end_rate[sk] = base_r
        prob_trees[sk] = {round(curr_lower, 2): 1.0}

    meetings_output = []

    for mtg in target_meetings:
        ym = (mtg.year, mtg.month)
        ym_prev = add_months(mtg.year, mtg.month, -1)
        ym_next = add_months(mtg.year, mtg.month, 1)

        s_mtg = zq_hist.get(ym)
        s_prev = zq_hist.get(ym_prev)
        s_next = zq_hist.get(ym_next)

        if s_mtg is None or s_mtg.empty:
            continue

        days_in_month = calendar.monthrange(mtg.year, mtg.month)[1]
        days_before = mtg.day
        days_after = days_in_month - days_before

        snap_probs = {}
        ease_pct, hold_pct, hike_pct = 0.0, 0.0, 0.0

        for sk in snap_keys:
            t_dt = snap_targets[sk]
            r_month, _ = get_rate_on_or_before(s_mtg, t_dt)
            if r_month is None:
                continue

            if ym_next not in fomc_months and s_next is not None and not s_next.empty:
                r_end, _ = get_rate_on_or_before(s_next, t_dt)
            else:
                if ym_prev not in fomc_months and s_prev is not None and not s_prev.empty:
                    r_start, _ = get_rate_on_or_before(s_prev, t_dt)
                else:
                    r_start = prev_end_rate[sk]

                if days_after > 0:
                    r_end = (r_month * days_in_month - days_before * r_start) / days_after
                else:
                    r_end = r_month

            delta_rate = r_end - prev_end_rate[sk]
            prev_end_rate[sk] = r_end

            steps = delta_rate / 0.25
            k_low = math.floor(steps)
            k_high = k_low + 1
            p_high = max(0.0, min(1.0, steps - k_low))
            p_low = 1.0 - p_high

            new_tree = {}
            for b_low, b_prob in prob_trees[sk].items():
                if b_prob < 1e-6:
                    continue
                t1 = round(b_low + k_low * 0.25, 2)
                t2 = round(b_low + k_high * 0.25, 2)
                new_tree[t1] = new_tree.get(t1, 0.0) + b_prob * p_low
                new_tree[t2] = new_tree.get(t2, 0.0) + b_prob * p_high

            prob_trees[sk] = new_tree

            formatted = {}
            for b_low, b_prob in new_tree.items():
                pct = b_prob * 100.0
                if sk == "now":
                    if b_low < curr_lower - 0.01:
                        ease_pct += pct
                    elif abs(b_low - curr_lower) <= 0.01:
                        hold_pct += pct
                    else:
                        hike_pct += pct
                if pct >= 0.05:
                    lbl = f"{int(round(b_low * 100))}-{int(round((b_low + 0.25) * 100))}"
                    formatted[lbl] = pct
            snap_probs[sk] = formatted

        meta_info = zq_meta.get(ym, {"contract": zq_ticker_for(mtg.year, mtg.month), "price": 0.0, "volume": 0})
        meetings_output.append({
            "date": mtg,
            "date_str": mtg.strftime("%d. %m. %Y"),
            "curr_bracket": f"{int(round(curr_lower * 100))}-{int(round((curr_lower + 0.25) * 100))}",
            "curr_lower": curr_lower,
            "effr_now": effr_now,
            "contract": meta_info["contract"],
            "price": meta_info["price"],
            "volume": meta_info["volume"],
            "ease": ease_pct,
            "hold": hold_pct,
            "hike": hike_pct,
            "snap_dates": snap_actual_dates,
            "probs": snap_probs
        })

    return meetings_output

@st.cache_data(ttl=3600)
def fetch_fng():
    try:
        r = requests.get('https://production.dataviz.cnn.io/index/fearandgreed/graphdata', headers=session.headers, timeout=5)
        data = r.json()
        return data['fear_and_greed']['score'], data['fear_and_greed']['rating']
    except Exception:
        return None, None

@st.cache_data(ttl=3600)
def fetch_macro_data():
    data = {}
    history = {}
    current_year = datetime.now().year
    
    for key, (ticker, name) in MACRO_TICKERS.items():
        try:
            tkr = yf.Ticker(ticker, session=session)
            hist = tkr.history(period="6y")
            if not hist.empty:
                current_price = float(hist['Close'].iloc[-1])
                prev_price = float(hist['Close'].iloc[-2]) if len(hist) > 1 else current_price
                
                if key == "FED":
                    hist['Close'] = 100 - hist['Close']
                    current_price = 100 - current_price
                    prev_price = 100 - prev_price
                
                abs_chg = current_price - prev_price
                pct_chg = ((current_price / prev_price) - 1) * 100 if prev_price and key not in RATES else None
                
                data[key] = {
                    "price": current_price,
                    "abs_chg": abs_chg,
                    "pct_chg": pct_chg
                }
                
                perf = {}
                perf[_["p_1w"]] = safe_iloc(hist, 5)
                perf[_["p_1m"]] = safe_iloc(hist, 21)
                
                ytd_df = hist[hist.index.year == current_year]
                perf[_["p_ytd"]] = ytd_df['Close'].iloc[0] if not ytd_df.empty else None
                
                perf[_["p_1y"]] = safe_iloc(hist, 252)
                perf[_["p_3y"]] = safe_iloc(hist, 252*3)
                perf[_["p_5y"]] = safe_iloc(hist, 252*5)
                
                calculated_perf = {}
                for p_key, p_val in perf.items():
                    if p_val is not None:
                        if key in RATES:
                            calculated_perf[p_key] = f"{(current_price - p_val) * 100:+.0f} bps"
                        else:
                            calculated_perf[p_key] = f"{((current_price / p_val) - 1) * 100:+.2f} %"
                    else:
                        calculated_perf[p_key] = "-"
                        
                data[key]["performance"] = calculated_perf

                hist['SMA50'] = hist['Close'].rolling(window=50).mean()
                hist['SMA200'] = hist['Close'].rolling(window=200).mean()
                history[key] = hist[['Close', 'SMA50', 'SMA200']]
        except Exception:
            pass
    return data, history

with st.spinner(_["loading"]):
    macro_data, macro_history = fetch_macro_data()
    fng_score, fng_rating = fetch_fng()
    fedwatch_meetings = fetch_cme_fedwatch_data()

if macro_data:
    tab_dash, tab_analysis, tab_fed, tab_ai = st.tabs([_["tab_dash"], _["tab_analysis"], _["tab_fed"], _["tab_ai"]])

    with tab_dash:
        def render_metric(col, key, is_curr=False, is_crypto=False):
            if key not in macro_data:
                col.metric(MACRO_TICKERS[key][1], "N/A")
                return
            
            d = macro_data[key]
            val = d["price"]
            abs_chg = d["abs_chg"]
            pct_chg = d["pct_chg"]
            
            if is_curr: val_str = f"${val:,.2f}"
            elif is_crypto: val_str = f"${val:,.0f}"
            elif key in RATES: val_str = f"{val:.2f} %"
            else: val_str = f"{val:,.2f}"
            
            sign = "-" if abs_chg < 0 else "+"
            val_abs = abs(abs_chg)
            
            if key in RATES:
                delta_str = f"{sign}{val_abs * 100:.1f} bps"
            else:
                if is_curr or is_crypto:
                    delta_str = f"{sign}${val_abs:,.2f} ({pct_chg:+.2f}%)" if pct_chg else f"{sign}${val_abs:,.2f}"
                else:
                    delta_str = f"{sign}{val_abs:,.2f} ({pct_chg:+.2f}%)" if pct_chg else f"{sign}{val_abs:,.2f}"
                    
            col.metric(MACRO_TICKERS[key][1], val_str, delta_str)

        st.subheader(_["metrics_h1"])
        c1, c2, c3, c4 = st.columns(4)
        render_metric(c1, "3M")
        render_metric(c2, "10Y")
        render_metric(c3, "30Y")
        render_metric(c4, "FED")
        
        st.subheader(_["metrics_h2"])
        i1, i2, i3, i4 = st.columns(4)
        render_metric(i1, "SP500")
        render_metric(i2, "NASDAQ")
        render_metric(i3, "RSP")
        render_metric(i4, "RUT")

        st.subheader(_["metrics_h3"])
        r1, r2, r3, r4, r5, r6 = st.columns(6)
        render_metric(r1, "VIX")
        render_metric(r2, "DXY")
        render_metric(r3, "BTC", is_crypto=True)
        render_metric(r4, "GOLD", is_curr=True)
        render_metric(r5, "WTI", is_curr=True)
        render_metric(r6, "BRENT", is_curr=True)

        st.markdown("---")
        st.subheader(_["h_eval"])
        
        ec1, ec2, ec3 = st.columns(3)
        y10 = macro_data.get("10Y", {}).get("price")
        y3m = macro_data.get("3M", {}).get("price")
        dxy = macro_data.get("DXY", {}).get("price")

        with ec1:
            st.markdown(f"**{_['eval_yc']}:**")
            if y10 is not None and y3m is not None:
                spread = y10 - y3m
                if spread < 0:
                    st.error(f"{_['eval_yc_inv']} (Spread: {spread:.2f} %)")
                else:
                    st.success(f"{_['eval_yc_norm']} (Spread: +{spread:.2f} %)")

        with ec2:
            if fng_score is not None:
                if fng_score < 25: 
                    state_text = "Extrémní strach" if current_lang == "CZ" else "Extreme Fear"
                    color = "#EF5350"
                elif fng_score < 45: 
                    state_text = "Strach" if current_lang == "CZ" else "Fear"
                    color = "#FFA726"
                elif fng_score <= 55: 
                    state_text = "Neutrální" if current_lang == "CZ" else "Neutral"
                    color = "#9E9E9E"
                elif fng_score <= 75: 
                    state_text = "Chamtivost" if current_lang == "CZ" else "Greed"
                    color = "#66BB6A"
                else: 
                    state_text = "Extrémní chamtivost" if current_lang == "CZ" else "Extreme Greed"
                    color = "#2E7D32"
                
                st.markdown(f"**{_['eval_fng']}:** <span style='color:{color}; font-weight:bold;'>{state_text}</span>", unsafe_allow_html=True)
                
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=fng_score,
                    gauge={
                        'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "white"},
                        'bar': {'color': "white", 'thickness': 0.15},
                        'steps': [
                            {'range': [0, 25], 'color': "#EF5350"},
                            {'range': [25, 45], 'color': "#FFA726"},
                            {'range': [45, 55], 'color': "#9E9E9E"},
                            {'range': [55, 75], 'color': "#66BB6A"},
                            {'range': [75, 100], 'color': "#2E7D32"}
                        ]
                    }
                ))
                fig_gauge.update_layout(template="plotly_dark", height=160, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig_gauge, use_container_width=True, config={'displayModeBar': False})
            else:
                st.markdown(f"**{_['eval_fng']}:**")
                st.info("Data nedostupná.")

        with ec3:
            st.markdown(f"**{_['eval_dxy']}:**")
            if dxy is not None:
                dxy_trend = ""
                if "DXY" in macro_history and not macro_history["DXY"].empty:
                    dxy_last = macro_history["DXY"].iloc[-1]
                    sma50_v = dxy_last.get("SMA50")
                    sma200_v = dxy_last.get("SMA200")
                    if pd.notna(sma50_v) and pd.notna(sma200_v):
                        if dxy > sma50_v and dxy > sma200_v:
                            dxy_trend = f" · {_['dxy_tr_up']}"
                        elif dxy < sma50_v and dxy < sma200_v:
                            dxy_trend = f" · {_['dxy_tr_dn']}"
                        else:
                            dxy_trend = f" · {_['dxy_tr_mix']}"

                if dxy >= 105.0:
                    st.error(f"{_['eval_dxy_ext']} (DXY: {dxy:.2f}{dxy_trend})")
                elif dxy >= 102.0:
                    st.warning(f"{_['eval_dxy_high']} (DXY: {dxy:.2f}{dxy_trend})")
                elif dxy >= 98.0:
                    st.info(f"{_['eval_dxy_neut']} (DXY: {dxy:.2f}{dxy_trend})")
                else:
                    st.success(f"{_['eval_dxy_low']} (DXY: {dxy:.2f}{dxy_trend})")

    with tab_analysis:
        asset_options = {name: key for key, (ticker, name) in MACRO_TICKERS.items() if key in macro_data}
        
        st.markdown(f"#### {_['perf_header']}")
        col_sel, col_chk = st.columns([3, 2])
        selected_asset_name = col_sel.selectbox("", list(asset_options.keys()), index=None, placeholder=_["perf_sel"], label_visibility="collapsed")
        
        s_col1, s_col2 = col_chk.columns(2)
        show_sma50 = s_col1.checkbox("Zobrazit SMA 50", value=True)
        show_sma200 = s_col2.checkbox("Zobrazit SMA 200", value=True)
        
        if selected_asset_name:
            sel_key = asset_options[selected_asset_name]
            sel_hist = macro_history[sel_key].dropna(subset=['Close'])
            sel_perf = macro_data[sel_key]["performance"]
            
            st.markdown(f"### {_['perf_mat']} — {selected_asset_name}")
            df_perf = pd.DataFrame([sel_perf])
            st.table(df_perf)
            
            fig_perf = go.Figure()
            fig_perf.add_trace(go.Scatter(x=sel_hist.index, y=sel_hist["Close"], mode='lines', name=selected_asset_name, line=dict(color='#2962FF', width=2)))
            
            if show_sma50 and "SMA50" in sel_hist.columns:
                fig_perf.add_trace(go.Scatter(x=sel_hist.index, y=sel_hist["SMA50"], mode='lines', name='SMA 50', line=dict(color='#00E676', width=1, dash='dash')))
            if show_sma200 and "SMA200" in sel_hist.columns:
                fig_perf.add_trace(go.Scatter(x=sel_hist.index, y=sel_hist["SMA200"], mode='lines', name='SMA 200', line=dict(color='#E91E63', width=1.5, dash='dashdot')))
            
            if sel_key == "FED":
                fig_perf.update_yaxes(autorange="reversed")
            
            fig_perf.update_xaxes(
                rangeselector=dict(
                    buttons=list([
                        dict(count=1, label="1M", step="month", stepmode="backward"),
                        dict(count=6, label="6M", step="month", stepmode="backward"),
                        dict(count=1, label="YTD", step="year", stepmode="todate"),
                        dict(count=1, label="1Y", step="year", stepmode="backward"),
                        dict(count=5, label="5Y", step="year", stepmode="backward"),
                        dict(step="all", label="MAX")
                    ]),
                    bgcolor="#1E1E1E", activecolor="#4CAF50", font=dict(color="white")
                )
            )
            
            fig_perf.update_layout(template="plotly_dark", height=400, margin=dict(l=0, r=0, t=10, b=0), hovermode='x unified')
            st.plotly_chart(fig_perf, use_container_width=True, config={'displayModeBar': False})

        st.markdown("---")
        
        st.markdown(f"#### {_['comp_header']}")
        selected_compare = st.multiselect("", list(asset_options.keys()), default=[], max_selections=5, placeholder=_["comp_sel"], label_visibility="collapsed")
        period = st.radio(_["comp_period"], ["1M", "6M", "YTD", "1Y", "3Y", "5Y"], horizontal=True, index=3)
        
        if selected_compare:
            fig_comp = go.Figure()
            period_map = {"1M": 21, "6M": 126, "1Y": 252, "3Y": 252*3, "5Y": 252*5}
            
            for asset_name in selected_compare:
                c_key = asset_options[asset_name]
                df_hist = macro_history[c_key].dropna(subset=['Close']).copy()
                
                if period == "YTD":
                    df_hist = df_hist[df_hist.index.year == datetime.now().year]
                else:
                    days = period_map.get(period, 252)
                    df_hist = df_hist.tail(days)
                    
                if not df_hist.empty:
                    first_val = df_hist['Close'].iloc[0]
                    pct_series = ((df_hist['Close'] / first_val) - 1) * 100 if first_val != 0 else df_hist['Close'] * 0
                    fig_comp.add_trace(go.Scatter(x=df_hist.index, y=pct_series, mode='lines', name=asset_name, line=dict(width=2)))
            
            fig_comp.update_layout(template="plotly_dark", height=400, margin=dict(l=0, r=0, t=10, b=0), hovermode='x unified', yaxis_ticksuffix="%")
            st.plotly_chart(fig_comp, use_container_width=True, config={'displayModeBar': False})

        st.markdown("---")
        
        st.subheader(_["sys_risk"])
        if "10Y" in macro_history and "3M" in macro_history:
            df_10y = macro_history["10Y"][['Close']].rename(columns={"Close": "10Y"})
            df_3m = macro_history["3M"][['Close']].rename(columns={"Close": "3M"})
            df_spread = df_10y.join(df_3m).dropna()
            df_spread["Spread"] = df_spread["10Y"] - df_spread["3M"]
            df_spread = df_spread.tail(252*5)
            
            fig_spread = go.Figure()
            fig_spread.add_trace(go.Scatter(x=df_spread.index, y=df_spread["Spread"], mode='lines', name='10Y - 3M Spread', line=dict(color='#E91E63', width=2)))
            fig_spread.add_hline(y=0, line_dash="dash", line_color="red")
            fig_spread.update_layout(title=_["chart_yc"], template="plotly_dark", height=300, margin=dict(l=0, r=0, t=40, b=0), hovermode='x unified')
            st.plotly_chart(fig_spread, use_container_width=True, config={'displayModeBar': False})
            
        if "VIX" in macro_history:
            df_vix = macro_history["VIX"].tail(252*5)
            fig_vix = go.Figure()
            fig_vix.add_trace(go.Scatter(x=df_vix.index, y=df_vix["Close"], mode='lines', name='VIX', line=dict(color='#FFA726', width=2)))
            fig_vix.add_hline(y=25, line_dash="dash", line_color="red")
            fig_vix.update_layout(title=_["chart_vix"], template="plotly_dark", height=300, margin=dict(l=0, r=0, t=40, b=0), hovermode='x unified')
            st.plotly_chart(fig_vix, use_container_width=True, config={'displayModeBar': False})

    with tab_fed:
        st.subheader(_["fed_title"])
        
        if fedwatch_meetings:
            mtg_labels = [m["date_str"] for m in fedwatch_meetings]
            sel_mtg_str = st.radio(_["fed_sel_mtg"], mtg_labels, horizontal=True)
            sel_mtg = next(m for m in fedwatch_meetings if m["date_str"] == sel_mtg_str)

            today = datetime.now()
            days_left = max(0, (sel_mtg["date"].date() - today.date()).days)

            fm1, fm2, fm3, fm4, fm5, fm6 = st.columns(6)
            fm1.metric(_["fed_contract"], sel_mtg["contract"].replace(".CBT", ""))
            fm2.metric(_["fed_price"], f"{sel_mtg['price']:.4f}")
            fm3.metric(_["fed_vol"], f"{sel_mtg['volume']:,}")
            fm4.metric(_["fed_ease"], f"{sel_mtg['ease']:.1f} %")
            fm5.metric(_["fed_hold"], f"{sel_mtg['hold']:.1f} %")
            fm6.metric(_["fed_hike"], f"{sel_mtg['hike']:.1f} %")

            curr_b = sel_mtg["curr_bracket"]
            st.markdown(
                f"<div style='text-align: center; margin-top: 14px; margin-bottom: 6px; font-size: 15px; color: #ECEFF1;'>"
                f"{_['fed_next']} <b>{sel_mtg['date_str']}</b> ({_['fed_days']} <b>{days_left}</b>)  |  "
                f"{_['fed_curr_lbl']} <b>{curr_b} bps</b> (EFFR: {sel_mtg['effr_now']:.2f} %)"
                f"</div>",
                unsafe_allow_html=True
            )

            probs_map = sel_mtg["probs"]
            all_brackets = sorted(
                {b for snap in probs_map.values() for b in snap.keys()},
                key=lambda x: int(x.split("-")[0])
            )

            now_snap = probs_map.get("now", {})
            x_vals = all_brackets
            y_vals = [now_snap.get(b, 0.0) for b in x_vals]

            fig_fed = go.Figure()
            fig_fed.add_trace(go.Bar(
                x=x_vals,
                y=y_vals,
                text=[f"{v:.1f}%" for v in y_vals],
                textposition='outside',
                marker_color=['#22C55E' if b == curr_b else '#2980B9' for b in x_vals]
            ))

            fig_fed.update_layout(
                template="plotly_dark",
                height=360,
                yaxis=dict(title=_["fed_y"], range=[0, 110], ticksuffix="%"),
                xaxis=dict(title=_["fed_x"], type="category"),
                margin=dict(l=0, r=0, t=10, b=0)
            )
            st.plotly_chart(fig_fed, use_container_width=True, config={'displayModeBar': False})

            sd = sel_mtg["snap_dates"]
            col_now = f"{_['f_now']} ({sd.get('now', '')})"
            col_1d = f"{_['f_1d']} ({sd.get('1d', '')})"
            col_1w = f"{_['f_1w']} ({sd.get('1w', '')})"
            col_1m = f"{_['f_1m']} ({sd.get('1m', '')})"

            rows_tbl = []
            for b in all_brackets:
                lbl_b = f"{b}{_['fed_curr_tbl']}" if b == curr_b else b
                rows_tbl.append({
                    _["f_tgt"]: lbl_b,
                    col_now: f"{probs_map.get('now', {}).get(b, 0.0):.1f}%",
                    col_1d: f"{probs_map.get('1d', {}).get(b, 0.0):.1f}%",
                    col_1w: f"{probs_map.get('1w', {}).get(b, 0.0):.1f}%",
                    col_1m: f"{probs_map.get('1m', {}).get(b, 0.0):.1f}%"
                })

            df_fed_prob = pd.DataFrame(rows_tbl).set_index(_["f_tgt"])
            st.table(df_fed_prob)
        else:
            st.warning(_["fed_err"])

    with tab_ai:
        if not api_key or not selected_model:
            st.warning(_["ai_no_key"])
        else:
            y10_v = macro_data.get("10Y", {}).get("price")
            y3m_v = macro_data.get("3M", {}).get("price")
            macro_snapshot = {
                "yield_curve_10y_minus_3m": round(y10_v - y3m_v, 2) if (y10_v is not None and y3m_v is not None) else None,
                "fear_and_greed": {"score": round(fng_score, 1), "rating": fng_rating} if fng_score is not None else None,
                "assets": {
                    k: {
                        "price": round(v["price"], 2),
                        "1w": v["performance"].get(_["p_1w"]),
                        "1m": v["performance"].get(_["p_1m"]),
                        "ytd": v["performance"].get(_["p_ytd"])
                    } for k, v in macro_data.items()
                },
                "fedwatch_next_3": [
                    {
                        "meeting": m["date_str"],
                        "current_bracket": m["curr_bracket"],
                        "ease_pct": round(m["ease"], 1),
                        "hold_pct": round(m["hold"], 1),
                        "hike_pct": round(m["hike"], 1),
                        "probs_now": {bk: round(bv, 1) for bk, bv in m["probs"].get("now", {}).items()}
                    } for m in (fedwatch_meetings[:3] if fedwatch_meetings else [])
                ]
            }
            macro_json_str = json.dumps(macro_snapshot, ensure_ascii=False)

            if st.button(_["ai_gen_btn"], type="primary", use_container_width=True):
                now_dt = datetime.now(ZoneInfo("Europe/Prague"))
                datum_str = now_dt.strftime("%d. %m. %Y %H:%M")
                lang_instr = "výhradně spisovnou, přirozenou češtinou bez omáček" if current_lang == "CZ" else "in clean, concise institutional English"
                prompt_mac = f"""Jsi hlavní makroekonomický stratég a portfolio manažer. Dnešní datum je {datum_str}.
Na základě PŘESNĚ TĚCHTO aktuálních makro dat a CME FedWatch vypracuj hutný institucionální makro rozbor {lang_instr} (rozsah 400–550 slov, začni rovnou bodem 1).

PŘÍSNÁ PRAVIDLA:
- Používej výhradně čísla z přiloženého JSONu. Nevymýšlej si žádná vlastní data.
- Vyhodnoť reálný režim trhu (Risk-On vs. Risk-Off) a šířku trhu (S&P 500 vs. RSP a Russell 2000).

STRUKTURA VÝSTUPU:
1. **MAKRO REŽIM, VÝNOSOVÁ KŘIVKA & FEDWATCH**
  - Rozeber spread 10Y-3M, úroveň 10Y/30Y výnosů a co trh naceňuje na nejbližších 3 zasedáních FOMC.
2. **AKCIOVÉ INDEXY, ŠÍŘKA TRHU & SENTIMENT**
  - Porovnej výkonnost S&P 500, NASDAQ, RSP (Equal Weight) a Russell 2000 v kontextu VIX a Fear & Greed.
3. **DOLAR (DXY), KOMODITY & LIKVIDITA**
  - Zhodnoť vliv DXY na zlato, ropu (WTI/Brent) a Bitcoin.
4. **AKČNÍ POZICOVÁNÍ PRO INVESTORA**
  - 3 konkrétní strategické závěry (alokace kapitálu, řízení rizika, na co si dát v příštím týdnu pozor).

SUROVÁ MAKRO DATA:
{macro_json_str}"""
                with st.spinner(_["ai_spin"]):
                    try:
                        memo_txt = call_llm_api([{"role": "user", "content": prompt_mac}], api_key, model_provider, selected_model, temperature=0.2, timeout=35, max_tokens=1800)
                        rep_id = f"{now_dt.strftime('%Y%m%d_%H%M%S')}_MACRO"
                        st.session_state.mac_ai_memo = {
                            "id": rep_id,
                            "datum": datum_str,
                            "hlavni_nadpis": f"Makro & FedWatch Rozbor ({datum_str})",
                            "obsah": memo_txt,
                            "chat": []
                        }
                        st.session_state.mac_ai_saved_id = None
                        st.session_state.mac_ai_chat = []
                    except Exception as e:
                        st.error(f"AI Error: {e}")

            if st.session_state.mac_ai_memo:
                mo = st.session_state.mac_ai_memo
                with st.container(border=True):
                    st.markdown(
                        f'<div class="mac-memo-meta">{mo["datum"]}  ·  AI MAKRO & FEDWATCH ROZBOR</div>',
                        unsafe_allow_html=True
                    )
                    st.markdown(mo["obsah"])

                saved_chat_len = len(mo.get("chat", []))
                curr_chat_len = len(st.session_state.mac_ai_chat)
                has_unsaved_chat = (st.session_state.mac_ai_saved_id == mo["id"] and curr_chat_len != saved_chat_len)

                ca1, ca2 = st.columns([4, 1.2])
                with ca1:
                    if st.session_state.mac_ai_saved_id == mo["id"] and not has_unsaved_chat:
                        st.info(_["ai_already_saved"])
                    else:
                        btn_lbl = (
                            f"Aktualizovat Rozbor + Chat ({curr_chat_len} zpráv) na GitHub"
                            if has_unsaved_chat else _["ai_save"]
                        )
                        if st.button(btn_lbl, key="save_mac_ai_btn"):
                            arch = load_macro_archive()
                            mo["chat"] = list(st.session_state.mac_ai_chat)
                            idx_ex = next((i for i, x in enumerate(arch) if x.get("id") == mo["id"]), None)
                            if idx_ex is not None:
                                arch[idx_ex] = mo
                            else:
                                arch.insert(0, mo)
                            save_macro_archive(arch, commit_msg=f"Macro AI: Uložen rozbor ({mo['datum']})")
                            st.session_state.mac_ai_memo = mo
                            st.session_state.mac_ai_saved_id = mo["id"]
                            st.success(_["ai_saved_ok"])
                with ca2:
                    if st.button(_["ai_hide"], use_container_width=True, key="hide_mac_ai_btn"):
                        st.session_state.mac_ai_memo = None
                        st.session_state.mac_ai_saved_id = None
                        st.rerun()

            c_ch1, c_ch2 = st.columns([5, 1.2])
            c_ch1.markdown(f'<div class="mac-sec-label">{_["ai_chat_h"]}</div>', unsafe_allow_html=True)
            if st.session_state.mac_ai_chat:
                if c_ch2.button(_["ai_clr_chat"], use_container_width=True, key="clr_mac_chat"):
                    st.session_state.mac_ai_chat = []
                    st.rerun()

            for msg in st.session_state.mac_ai_chat:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            if q_mac := st.chat_input(_["ai_chat_ph"], key="mac_ai_chat_in"):
                st.session_state.mac_ai_chat.append({"role": "user", "content": q_mac})
                with st.chat_message("user"):
                    st.markdown(q_mac)
                with st.chat_message("assistant"):
                    with st.spinner(_["ai_spin"]):
                        lang_rep = "Odpovídej čistou češtinou, věcně a s přesnými čísly." if current_lang == "CZ" else "Answer in clean, concise English with exact numbers."
                        msgs = [{"role": "system", "content": f"Jsi Chief Macro Strategist. Máš aktuální makro data a FedWatch: {macro_json_str}. {lang_rep}"}]
                        for m in st.session_state.mac_ai_chat[-6:-1]:
                            msgs.append({"role": m["role"], "content": m["content"]})
                        msgs.append({"role": "user", "content": q_mac})
                        try:
                            ans = call_llm_api(msgs, api_key, model_provider, selected_model, temperature=0.2, timeout=30, max_tokens=1000)
                        except Exception as e:
                            ans = f"AI Error ({e})."
                        st.markdown(ans)
                if not ans.startswith("AI Error"):
                    st.session_state.mac_ai_chat.append({"role": "assistant", "content": ans})
                    st.rerun()

            all_mac_arch = load_macro_archive()
            if all_mac_arch:
                st.markdown("---")
                st.markdown(f'<div class="mac-sec-label">{_["ai_saved_list"]} · {len(all_mac_arch)}</div>', unsafe_allow_html=True)
                for sm in all_mac_arch:
                    chat_cnt = len(sm.get("chat", []))
                    chat_tag = f" · {chat_cnt} zpráv" if chat_cnt > 0 else ""
                    sc1, sc2, sc3 = st.columns([5, 1, 1])
                    sc1.markdown(f"`{sm.get('datum', '')}` · **{sm.get('hlavni_nadpis', '')}**{chat_tag}")
                    if sc2.button(_["ai_load"], key=f"load_mac_{sm.get('id')}", use_container_width=True):
                        st.session_state.mac_ai_memo = sm
                        st.session_state.mac_ai_saved_id = sm.get("id")
                        st.session_state.mac_ai_chat = list(sm.get("chat", []))
                        st.rerun()
                    if sc3.button(_["ai_del"], key=f"del_mac_{sm.get('id')}", use_container_width=True):
                        new_arch = [r for r in all_mac_arch if r.get("id") != sm.get("id")]
                        save_macro_archive(new_arch, commit_msg="Macro AI: Smazán rozbor")
                        if st.session_state.mac_ai_memo and st.session_state.mac_ai_memo.get("id") == sm.get("id"):
                            st.session_state.mac_ai_memo = None
                            st.session_state.mac_ai_chat = []
                        st.rerun()