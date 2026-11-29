import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import json
import os
import sys
import math
import random
import subprocess
import urllib.request
import urllib.error
from datetime import datetime
from zoneinfo import ZoneInfo
import plotly.graph_objects as go

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | OPTIONS", layout="wide", initial_sidebar_state="collapsed")

# --- DIRECTORY MANAGEMENT ---
aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
OPT_ARCHIVE_FILE = os.path.join(hlavni_slozka, "options_ai_archive.json")

import menu
menu.vykresli_menu()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0"
]

# --- INSTITUTIONAL TERMINAL CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

.opt-sec-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 18px 0 10px 0;
}
.opt-regime-bar {
    width: 100%;
    padding: 12px 18px;
    border-radius: 6px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.84rem;
    margin: 10px 0 18px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}
.opt-memo-meta {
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

current_lang = st.session_state.get("lang", "CZ")

# --- DICTIONARY ---
t = {
    "CZ": {
        "title": "OPČNÍ RADAR & GAMMA EXPOSURE",
        "desc": "INSTITUCIONÁLNÍ ANALÝZA OPČNÍCH ŘETĚZCŮ, GEX (GAMMA EXPOSURE), MAX PAIN, EXPECTED MOVE, SMART MONEY FLOW A AI ROZBOR.",
        "help_title": "NÁPOVĚDA & VYSVĚTLIVKY (CO CO ZNAMENÁ)",
        "help_text": """
* **Spot Cena & DTE:** Aktuální tržní cena akcie a počet kalendářních dnů do vypršení opcí (*Days to Expiration*).
* **Expected Move (ATM):** Očekávaný cenový pohyb do expirace odvozený z ceny ATM Straddle (Call + Put na aktuální ceně). V grafu je vyznačen modrým pásmem.
* **Put/Call Ratio (PCR):** Poměr objemu Put opcí ku Call opcím. Hodnota **> 1.15** značí defenzivní zajišťování (Bearish), **< 0.80** převahu sázek na růst (Bullish).
* **Max Pain:** Cenová úroveň (strike), na které při expiraci vyprší nejvyšší celková dolarová hodnota opcí bezcenně. Cena má před expirací často tendenci k této úrovni tíhnout.
* **Call Wall (Rezistence) & Put Wall (Support):** Striky s nejvyšším Open Interestem (nebo Volume). Fungují jako magnety a silné technické bariéry, které market makeři brání.
* **Net GEX (Gamma Exposure):** Měří, jak musí market makeři (dealeři) zajišťovat své knihy při 1% pohybu ceny.
  * **Pozitivní Gamma (+GEX):** Dealeři nakupují poklesy a prodávají růsty → **tlumí volatilitu**, trh se drží v rozpětí.
  * **Negativní Gamma (-GEX):** Dealeři prodávají do poklesu a nakupují do růstu → **akceleruje trendy a prudké pohyby**.
* **IV Skew (Volatility Smile):** Porovnání implikované volatility (IV) napříč striky. Pokud je Put IV výrazně výše než Call IV, trh platí vysokou prémii za pojištění proti pádu.
* **Neobvyklá aktivita (Unusual Activity / Flow):** Kontrakty, kde dnešní **Volume > Open Interest**. Značí otevírání čerstvých institucionálních pozic.
        """,
        "db_select": "DATABÁZE",
        "custom_tick": "VLASTNÍ TICKER",
        "loading": "STAHOVÁNÍ OPČNÍHO ŘETĚZCE...",
        "err_data": "OPČNÍ DATA PRO TENTO TICKER NEJSOU DOSTUPNÁ.",
        "exp_lbl": "EXPIRAČNÍ DATUM:",
        "zoom_lbl": "ROZSAH GRAFU KOLEM SPOT CENY (± %):",
        "bear": "BEARISH (Puts)",
        "bull": "BULLISH (Calls)",
        "neut": "NEUTRÁLNÍ",
        "no_sent": "NEDOSTATEK DAT",
        "gex_pos": "POZITIVNÍ GAMMA (Tlumení volatility / Mean-reversion)",
        "gex_neg": "NEGATIVNÍ GAMMA (Akcelerace pohybů / Vyšší volatilita)",
        "tab_dash": "OPČNÍ ZDI & PŘEHLED",
        "tab_gex": "GEX & VOLATILITA (SKEW)",
        "tab_uoa": "NEOBVYKLÁ AKTIVITA (FLOW)",
        "tab_ai": "AI ANALÝZA OPČNÍHO TOKU",
        "tab_raw": "SUROVÝ ŘETĚZEC (CHAIN)",
        "spot_lbl": "Spot Cena",
        "exp_move_lbl": "Expected Move (ATM)",
        "max_pain_lbl": "Max Pain",
        "net_gex_lbl": "NET GEX (NA 1% POHYB)",
        "wall_call": "Call Wall (Rezistence)",
        "wall_put": "Put Wall (Support)",
        "chart_h": "DISTRIBUCE KONTRAKTŮ (OPČNÍ ZDI & EXPECTED MOVE)",
        "gex_chart_h": "NET GAMMA EXPOSURE (GEX) PODLE STRIKU",
        "skew_chart_h": "VOLATILITY SMILE / IV SKEW (CALLS VS. PUTS)",
        "uoa_h": "NEOBVYKLÁ OPČNÍ AKTIVITA (VOLUME > OPEN INTEREST)",
        "uoa_desc": "Kontrakty, kde dnešní objem (Volume) převyšuje celkový Open Interest — signál otevírání čerstvých institucionálních pozic.",
        "uoa_empty": "Pro tuto expiraci nebyla detekována žádná výrazná neobvyklá aktivita (Vol > OI).",
        "leg_call": "Calls (Rezistence)",
        "leg_put": "Puts (Support)",
        "axis_x": "Strike Cena (USD)",
        "axis_y": "Objem kontraktů",
        "axis_gex": "Net GEX ($M / 1% pohyb)",
        "axis_iv": "Implikovaná volatilita (%)",
        "raw_call": "CALL OPCE (Právo nakoupit)",
        "raw_put": "PUT OPCE (Právo prodat)",
        "err_load": "Chyba při načítání opčního řetězce:",
        "src_lbl": "Zdroj dat:",
        "ai_no_key": "Pro AI analýzu nastavte GROQ_API_KEY v Secrets a vyberte model v Nastavení.",
        "ai_gen_btn": "Vygenerovat AI kvantitativní rozbor opčního řetězce",
        "ai_spin": "AI vyhodnocuje GEX režim, opční zdi, Expected Move a Smart Money Flow...",
        "ai_save": "Uložit do options_ai_archive.json (GitHub)",
        "ai_saved_ok": "Analýza uložena do archivu a synchronizována na GitHub.",
        "ai_already_saved": "Tato analýza je již uložená.",
        "ai_hide": "Skrýt analýzu",
        "ai_saved_list": "ULOŽENÉ OPČNÍ AI ANALÝZY",
        "ai_load": "Načíst",
        "ai_del": "Smazat",
        "ai_chat_h": "KONZULTACE S AI NAD TÍMTO OPČNÍM ŘETĚZCEM",
        "ai_chat_ph": "Zeptejte se na klíčové úrovně, hedging, volatilitu nebo UOA...",
        "ai_clr_chat": "Nový chat"
    },
    "EN": {
        "title": "OPTIONS RADAR & GAMMA EXPOSURE",
        "desc": "INSTITUTIONAL OPTION CHAIN ANALYSIS, GEX (GAMMA EXPOSURE), MAX PAIN, EXPECTED MOVE, SMART MONEY FLOW & AI BRIEF.",
        "help_title": "GUIDE & GLOSSARY (METRIC EXPLANATIONS)",
        "help_text": """
* **Spot Price & DTE:** Current underlying stock price and calendar Days to Expiration.
* **Expected Move (ATM):** Implied price range until expiration derived from the ATM Straddle (Call + Put). Shaded in blue on the chart.
* **Put/Call Ratio (PCR):** Ratio of Put volume/OI to Call volume/OI. **> 1.15** indicates defensive hedging (Bearish), **< 0.80** bullish positioning.
* **Max Pain:** Strike price where the maximum total dollar value of options would expire worthless. Price often gravitates near this level into expiration.
* **Call Wall (Resistance) & Put Wall (Support):** Strikes with the largest Open Interest (or Volume). They act as key dealer-defended magnets and barriers.
* **Net GEX (Gamma Exposure):** Measures dealer hedging flows per 1% spot move.
  * **Positive Gamma (+GEX):** Dealers buy dips and sell rips → **suppresses volatility**, range-bound action.
  * **Negative Gamma (-GEX):** Dealers sell into drops and buy into rallies → **accelerates trends and volatility**.
* **IV Skew (Volatility Smile):** Implied Volatility across strikes. Elevated Put IV vs. Call IV signals heavy downside crash protection demand.
* **Unusual Activity (Flow):** Contracts where daily **Volume > Open Interest**, signaling fresh institutional positioning.
        """,
        "db_select": "DATABASE",
        "custom_tick": "CUSTOM TICKER",
        "loading": "LOADING OPTION CHAIN...",
        "err_data": "OPTIONS DATA FOR THIS TICKER NOT AVAILABLE.",
        "exp_lbl": "EXPIRATION DATE:",
        "zoom_lbl": "CHART RANGE AROUND SPOT (± %):",
        "bear": "BEARISH (Puts)",
        "bull": "BULLISH (Calls)",
        "neut": "NEUTRAL",
        "no_sent": "INSUFFICIENT DATA",
        "gex_pos": "POSITIVE GAMMA (Vol suppression / Mean-reversion)",
        "gex_neg": "NEGATIVE GAMMA (Trend acceleration / Higher vol)",
        "tab_dash": "OPTION WALLS & OVERVIEW",
        "tab_gex": "GEX & VOLATILITY (SKEW)",
        "tab_uoa": "UNUSUAL ACTIVITY (FLOW)",
        "tab_ai": "AI OPTIONS ANALYSIS",
        "tab_raw": "RAW OPTION CHAIN",
        "spot_lbl": "Spot Price",
        "exp_move_lbl": "Expected Move (ATM)",
        "max_pain_lbl": "Max Pain",
        "net_gex_lbl": "NET GEX (PER 1% MOVE)",
        "wall_call": "Call Wall (Resistance)",
        "wall_put": "Put Wall (Support)",
        "chart_h": "CONTRACT DISTRIBUTION (OPTION WALLS & EXPECTED MOVE)",
        "gex_chart_h": "NET GAMMA EXPOSURE (GEX) BY STRIKE",
        "skew_chart_h": "VOLATILITY SMILE / IV SKEW (CALLS VS. PUTS)",
        "uoa_h": "UNUSUAL OPTIONS ACTIVITY (VOLUME > OPEN INTEREST)",
        "uoa_desc": "Contracts where daily Volume exceeds total Open Interest — signaling fresh institutional positioning.",
        "uoa_empty": "No significant unusual activity (Vol > OI) detected for this expiration.",
        "leg_call": "Calls (Resistance)",
        "leg_put": "Puts (Support)",
        "axis_x": "Strike Price (USD)",
        "axis_y": "Contract Volume",
        "axis_gex": "Net GEX ($M / 1% move)",
        "axis_iv": "Implied Volatility (%)",
        "raw_call": "CALL OPTIONS (Right to Buy)",
        "raw_put": "PUT OPTIONS (Right to Sell)",
        "err_load": "Error loading option chain:",
        "src_lbl": "Data source:",
        "ai_no_key": "Configure GROQ_API_KEY in Secrets and select a model in Settings.",
        "ai_gen_btn": "Generate AI Quantitative Options Analysis",
        "ai_spin": "AI is evaluating GEX regime, option walls, Expected Move & Smart Money Flow...",
        "ai_save": "Save to options_ai_archive.json (GitHub)",
        "ai_saved_ok": "Analysis saved to archive and synced to GitHub.",
        "ai_already_saved": "This analysis is already saved.",
        "ai_hide": "Hide analysis",
        "ai_saved_list": "SAVED OPTIONS AI ANALYSES",
        "ai_load": "Load",
        "ai_del": "Delete",
        "ai_chat_h": "AI CONSULTATION ON THIS OPTION CHAIN",
        "ai_chat_ph": "Ask about key levels, hedging, volatility, or UOA...",
        "ai_clr_chat": "Clear chat"
    }
}
_ = t.get(current_lang, t["CZ"])

st.title(_["title"])
st.caption(_["desc"])

with st.expander(_["help_title"], expanded=False):
    st.markdown(_["help_text"])

st.markdown("---")

# --- GITHUB & ARCHIVE HELPERS ---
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

def load_opt_archive():
    if os.path.exists(OPT_ARCHIVE_FILE):
        try:
            with open(OPT_ARCHIVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    return d
        except Exception:
            pass
    return []

def save_opt_archive(arch_list, commit_msg="Options AI: Aktualizace archivu"):
    with open(OPT_ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(arch_list, f, indent=4, ensure_ascii=False)
    git_sync_file(OPT_ARCHIVE_FILE, commit_msg)

def load_data():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return {"portfolio": data, "watchlist": [], "settings": {}}
                return data
        except Exception as e:
            st.error(f"Kritická chyba při čtení watchlist.json: {e}")
            st.stop()
    st.error(f"Soubor watchlist.json nebyl nalezen na cestě: {WATCHLIST_FILE}")
    st.stop()

data = load_data()
all_tickers = list(dict.fromkeys(data.get("portfolio", []) + data.get("watchlist", [])))
saved_settings = data.get("settings", {})

api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

# --- SESSION STATE FOR AI ---
for k, v in [
    ("opt_ai_ctx_key", None),
    ("opt_ai_memo", None),
    ("opt_ai_saved_id", None),
    ("opt_ai_chat", [])
]:
    if k not in st.session_state:
        st.session_state[k] = v

# --- GROQ / OPENAI API ---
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

def call_llm_api(messages, api_klic, provider, model_name, temperature=0.2, timeout=35, max_tokens=1600):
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

c1, c2 = st.columns([4, 2])
ph_text = "Vyhledat..." if current_lang == "CZ" else "Search..."
ph_db = "Vybrat..." if current_lang == "CZ" else "Select..."

custom_tick = c1.text_input(_["custom_tick"], placeholder=ph_text)
sel_tick = c2.selectbox(_["db_select"], all_tickers, index=None, placeholder=ph_db)

final_tick = custom_tick.upper().strip() if custom_tick.strip() else sel_tick

# --- QUANT HELPERS ---
def bs_gamma(S, K, T, sigma, r=0.045):
    if S <= 0 or K <= 0 or T <= 0 or sigma <= 0.001:
        return 0.0
    try:
        sqrt_t = math.sqrt(T)
        d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * sqrt_t)
        pdf = math.exp(-0.5 * d1 * d1) / math.sqrt(2.0 * math.pi)
        return pdf / (S * sigma * sqrt_t)
    except Exception:
        return 0.0

def calc_max_pain(calls, puts):
    strikes = sorted(set(calls["strike"].tolist() + puts["strike"].tolist()))
    if not strikes:
        return None
    best_strike, min_pain = None, float("inf")
    c_strikes = calls["strike"].values
    c_oi = calls["openInterest"].values
    p_strikes = puts["strike"].values
    p_oi = puts["openInterest"].values

    for k in strikes:
        call_loss = ((k - c_strikes).clip(min=0) * c_oi).sum()
        put_loss = ((p_strikes - k).clip(min=0) * p_oi).sum()
        total_pain = call_loss + put_loss
        if total_pain < min_pain:
            min_pain = total_pain
            best_strike = k
    return best_strike

def calc_expected_move(calls, puts, spot):
    if not spot or spot <= 0 or calls.empty or puts.empty:
        return None, None
    c_idx = (calls["strike"] - spot).abs().idxmin()
    p_idx = (puts["strike"] - spot).abs().idxmin()
    c_row = calls.loc[c_idx]
    p_row = puts.loc[p_idx]

    c_mid = (c_row["bid"] + c_row["ask"]) / 2.0 if (c_row["bid"] > 0 and c_row["ask"] > 0) else c_row["lastPrice"]
    p_mid = (p_row["bid"] + p_row["ask"]) / 2.0 if (p_row["bid"] > 0 and p_row["ask"] > 0) else p_row["lastPrice"]
    straddle = float(c_mid + p_mid)
    if straddle <= 0:
        return None, None
    em_usd = straddle * 0.85
    em_pct = (em_usd / spot) * 100.0
    return em_usd, em_pct

@st.cache_data(ttl=300, show_spinner=False)
def fetch_spot_price(ticker):
    try:
        tkr = yf.Ticker(ticker)
        p = tkr.fast_info.get("lastPrice")
        if p and p > 0:
            return float(p)
        h = tkr.history(period="2d")
        if not h.empty:
            return float(h["Close"].iloc[-1])
    except Exception:
        pass
    return None

@st.cache_data(ttl=300, show_spinner=False)
def fetch_cboe_options(ticker):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json"
    }
    for url in [
        f"https://cdn.cboe.com/api/global/delayed_quotes/options/{ticker}.json",
        f"https://cdn.cboe.com/api/global/delayed_quotes/options/_{ticker}.json"
    ]:
        try:
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code == 200:
                payload = r.json()
                d_block = payload.get("data", {})
                spot_cboe = d_block.get("current_price") or d_block.get("close")
                opts = d_block.get("options", [])
                if not opts:
                    continue
                rows = []
                for o in opts:
                    sym = o.get("option", "")
                    tail = sym[-15:]
                    if len(tail) == 15 and tail[6] in ("C", "P"):
                        exp_raw = tail[:6]
                        exp_str = f"20{exp_raw[:2]}-{exp_raw[2:4]}-{exp_raw[4:6]}"
                        opt_type = tail[6]
                        strike = int(tail[7:]) / 1000.0
                        rows.append({
                            "expiration": exp_str,
                            "type": opt_type,
                            "strike": strike,
                            "lastPrice": o.get("last_trade_price", 0.0) or 0.0,
                            "bid": o.get("bid", 0.0) or 0.0,
                            "ask": o.get("ask", 0.0) or 0.0,
                            "volume": o.get("volume", 0) or 0,
                            "openInterest": o.get("open_interest", 0) or 0,
                            "impliedVolatility": o.get("iv", 0.0) or 0.0,
                            "delta": o.get("delta", 0.0) or 0.0,
                            "gamma": o.get("gamma", 0.0) or 0.0
                        })
                if rows:
                    return pd.DataFrame(rows), (float(spot_cboe) if spot_cboe else None)
        except Exception:
            continue
    return pd.DataFrame(), None

@st.cache_data(ttl=300, show_spinner=False)
def get_yf_expirations(ticker):
    try:
        return list(yf.Ticker(ticker).options)
    except Exception:
        return []

@st.cache_data(ttl=300, show_spinner=False)
def get_yf_chain(ticker, exp_date):
    chain = yf.Ticker(ticker).option_chain(exp_date)
    return chain.calls.copy(), chain.puts.copy()

if final_tick:
    df_cboe, spot_price = fetch_cboe_options(final_tick)
    source_name = "CBOE Delayed Feed"

    if not df_cboe.empty:
        expirations = sorted(df_cboe["expiration"].unique().tolist())
    else:
        source_name = "Yahoo Finance"
        expirations = get_yf_expirations(final_tick)

    if not spot_price:
        spot_price = fetch_spot_price(final_tick)

    if not expirations:
        st.error(_["err_data"])
    else:
        col_exp, col_zoom, col_src = st.columns([2.5, 2.5, 1.2])
        selected_exp = col_exp.selectbox(_["exp_lbl"], expirations)
        zoom_pct = col_zoom.slider(_["zoom_lbl"], min_value=5, max_value=60, value=20, step=5)
        col_src.markdown(f"<div style='padding-top:28px; text-align:right; color:#71717A; font-family:JetBrains Mono,monospace; font-size:0.78rem;'>{_['src_lbl']} <b>{source_name}</b></div>", unsafe_allow_html=True)

        ctx_key = f"{final_tick}_{selected_exp}"
        if st.session_state.opt_ai_ctx_key != ctx_key:
            st.session_state.opt_ai_ctx_key = ctx_key
            st.session_state.opt_ai_memo = None
            st.session_state.opt_ai_saved_id = None
            st.session_state.opt_ai_chat = []

        with st.spinner(f"{_['loading']} {selected_exp}"):
            try:
                if not df_cboe.empty:
                    sub = df_cboe[df_cboe["expiration"] == selected_exp]
                    calls = sub[sub["type"] == "C"].sort_values("strike").reset_index(drop=True)
                    puts = sub[sub["type"] == "P"].sort_values("strike").reset_index(drop=True)
                else:
                    calls, puts = get_yf_chain(final_tick, selected_exp)
                    calls["delta"] = 0.0
                    calls["gamma"] = 0.0
                    puts["delta"] = 0.0
                    puts["gamma"] = 0.0

                try:
                    dte_days = max(1, (datetime.strptime(selected_exp, "%Y-%m-%d").date() - datetime.now().date()).days)
                except Exception:
                    dte_days = 7
                T_years = dte_days / 365.0

                for df_opt in (calls, puts):
                    for col_n in ("openInterest", "volume", "lastPrice", "bid", "ask", "impliedVolatility", "gamma", "delta"):
                        df_opt[col_n] = pd.to_numeric(df_opt.get(col_n, 0), errors="coerce").fillna(0.0)
                    if spot_price and (df_opt["gamma"].abs().sum() == 0):
                        df_opt["gamma"] = df_opt.apply(
                            lambda r: bs_gamma(spot_price, r["strike"], T_years, r["impliedVolatility"]), axis=1
                        )

                total_call_oi = calls["openInterest"].sum()
                total_put_oi = puts["openInterest"].sum()

                use_volume = (total_call_oi == 0 or total_put_oi == 0) and (calls["volume"].sum() > 0 or puts["volume"].sum() > 0)
                metric_col = "volume" if use_volume else "openInterest"
                lbl_suffix = "(Vol)" if use_volume else "(OI)"

                total_call_metric = calls[metric_col].sum()
                total_put_metric = puts[metric_col].sum()

                if total_call_metric > 0 and total_put_metric > 0:
                    pcr_val = total_put_metric / total_call_metric
                    pcr_str = f"{pcr_val:.2f}"
                    sentiment = _["bear"] if pcr_val > 1.15 else (_["bull"] if pcr_val < 0.80 else _["neut"])
                else:
                    pcr_val = None
                    pcr_str = "N/A"
                    sentiment = _["no_sent"]

                call_wall_strike = calls.loc[calls[metric_col].idxmax()]["strike"] if not calls.empty and total_call_metric > 0 else None
                put_wall_strike = puts.loc[puts[metric_col].idxmax()]["strike"] if not puts.empty and total_put_metric > 0 else None
                max_pain_strike = calc_max_pain(calls, puts) if (total_call_oi > 0 or total_put_oi > 0) else None
                em_usd, em_pct = calc_expected_move(calls, puts, spot_price)

                net_gex_total_m = 0.0
                df_gex = pd.DataFrame()
                if spot_price and spot_price > 0:
                    calls["gex_m"] = calls["gamma"] * calls["openInterest"] * 100.0 * (spot_price ** 2) * 0.01 / 1e6
                    puts["gex_m"] = -1.0 * puts["gamma"] * puts["openInterest"] * 100.0 * (spot_price ** 2) * 0.01 / 1e6

                    g_c = calls[["strike", "gex_m"]].rename(columns={"gex_m": "call_gex"})
                    g_p = puts[["strike", "gex_m"]].rename(columns={"gex_m": "put_gex"})
                    df_gex = pd.merge(g_c, g_p, on="strike", how="outer").fillna(0.0).sort_values("strike")
                    df_gex["net_gex"] = df_gex["call_gex"] + df_gex["put_gex"]
                    net_gex_total_m = float(df_gex["net_gex"].sum())

                c_u = calls.copy()
                c_u["Type"] = "CALL"
                p_u = puts.copy()
                p_u["Type"] = "PUT"
                df_all = pd.concat([c_u, p_u], ignore_index=True)
                df_all["mid"] = df_all.apply(lambda r: (r["bid"] + r["ask"]) / 2.0 if (r["bid"] > 0 and r["ask"] > 0) else r["lastPrice"], axis=1)
                df_all["Vol/OI"] = df_all.apply(lambda r: r["volume"] / r["openInterest"] if r["openInterest"] > 0 else float(r["volume"]), axis=1)
                df_all["Premium ($)"] = df_all["volume"] * df_all["mid"] * 100.0
                uoa = df_all[(df_all["volume"] >= 50) & (df_all["volume"] > df_all["openInterest"])].sort_values("Premium ($)", ascending=False).head(20)

                if spot_price and spot_price > 0:
                    low_b = spot_price * (1.0 - zoom_pct / 100.0)
                    high_b = spot_price * (1.0 + zoom_pct / 100.0)
                    calls_z = calls[(calls["strike"] >= low_b) & (calls["strike"] <= high_b)]
                    puts_z = puts[(puts["strike"] >= low_b) & (puts["strike"] <= high_b)]
                    df_gex_z = df_gex[(df_gex["strike"] >= low_b) & (df_gex["strike"] <= high_b)] if not df_gex.empty else df_gex
                else:
                    calls_z, puts_z, df_gex_z = calls, puts, df_gex

                # --- HORNÍ INSTITUCIONÁLNÍ METRIKY ---
                m1, m2, m3, m4, m5, m6 = st.columns(6)
                m1.metric(_["spot_lbl"], f"${spot_price:,.2f}" if spot_price else "N/A", f"DTE: {dte_days}d", delta_color="off")
                m2.metric(_["exp_move_lbl"], f"±${em_usd:,.2f}" if em_usd else "N/A", f"±{em_pct:.2f}%" if em_pct else "", delta_color="off")
                m3.metric(f"Put/Call {lbl_suffix}", pcr_str, sentiment, delta_color="off")
                m4.metric(_["max_pain_lbl"], f"${max_pain_strike:,.2f}" if max_pain_strike else "N/A")
                m5.metric(_["wall_call"], f"${call_wall_strike:,.2f}" if call_wall_strike else "N/A")
                m6.metric(_["wall_put"], f"${put_wall_strike:,.2f}" if put_wall_strike else "N/A")

                if net_gex_total_m != 0:
                    gex_regime = _["gex_pos"] if net_gex_total_m > 0 else _["gex_neg"]
                    bar_bg = "rgba(34, 197, 94, 0.10)" if net_gex_total_m > 0 else "rgba(239, 68, 68, 0.10)"
                    bar_bd = "#22C55E" if net_gex_total_m > 0 else "#EF4444"
                    st.markdown(
                        f'<div class="opt-regime-bar" style="background:{bar_bg}; border:1px solid {bar_bd}; color:#F4F4F5;">'
                        f'<span><b>{_["net_gex_lbl"]}:</b> <span style="color:{bar_bd}; font-weight:700;">{net_gex_total_m:+,.2f} M USD</span></span>'
                        f'<span style="color:#D4D4D8;">{gex_regime}</span>'
                        f'</div>',
                        unsafe_allow_html=True
                    )

                tab_dash, tab_gex, tab_uoa, tab_ai, tab_raw = st.tabs([_["tab_dash"], _["tab_gex"], _["tab_uoa"], _["tab_ai"], _["tab_raw"]])

                # --- TAB 1: OPČNÍ ZDI ---
                with tab_dash:
                    st.markdown(f'<div class="opt-sec-label">{_["chart_h"]}</div>', unsafe_allow_html=True)
                    fig = go.Figure()

                    if not calls_z.empty and total_call_metric > 0:
                        fig.add_trace(go.Bar(x=calls_z["strike"], y=calls_z[metric_col], name=_["leg_call"], marker_color="#26A69A", opacity=0.85))
                    if not puts_z.empty and total_put_metric > 0:
                        fig.add_trace(go.Bar(x=puts_z["strike"], y=puts_z[metric_col], name=_["leg_put"], marker_color="#EF5350", opacity=0.85))

                    if spot_price:
                        fig.add_vline(x=spot_price, line_width=2, line_dash="solid", line_color="#FFFFFF", annotation_text=f"Spot ${spot_price:.2f}", annotation_position="top")
                    if max_pain_strike and (not spot_price or (low_b <= max_pain_strike <= high_b)):
                        fig.add_vline(x=max_pain_strike, line_width=1.5, line_dash="dot", line_color="#F59E0B", annotation_text=f"Max Pain ${max_pain_strike:.0f}", annotation_position="bottom right")
                    if spot_price and em_usd:
                        fig.add_vrect(x0=spot_price - em_usd, x1=spot_price + em_usd, fillcolor="rgba(59, 130, 246, 0.08)", line_width=0)

                    fig.update_layout(
                        template="plotly_dark", paper_bgcolor="#0D0F12", plot_bgcolor="#0D0F12",
                        barmode="group", margin=dict(l=0, r=0, t=25, b=0), height=480,
                        hovermode="x unified", xaxis_title=_["axis_x"], yaxis_title=_["axis_y"],
                        yaxis=dict(fixedrange=False, showgrid=True, gridcolor="#1F2227"),
                        xaxis=dict(fixedrange=False, showgrid=False)
                    )
                    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

                # --- TAB 2: GEX & VOLATILITY SKEW ---
                with tab_gex:
                    st.markdown(f'<div class="opt-sec-label">{_["gex_chart_h"]}</div>', unsafe_allow_html=True)
                    if not df_gex_z.empty:
                        fig_gex = go.Figure()
                        bar_colors = ["#22C55E" if v >= 0 else "#EF4444" for v in df_gex_z["net_gex"]]
                        fig_gex.add_trace(go.Bar(x=df_gex_z["strike"], y=df_gex_z["net_gex"], name="Net GEX ($M)", marker_color=bar_colors))
                        if spot_price:
                            fig_gex.add_vline(x=spot_price, line_width=2, line_dash="solid", line_color="#FFFFFF", annotation_text=f"Spot ${spot_price:.2f}", annotation_position="top")
                        fig_gex.add_hline(y=0, line_width=1, line_color="#71717A")
                        fig_gex.update_layout(
                            template="plotly_dark", paper_bgcolor="#0D0F12", plot_bgcolor="#0D0F12",
                            margin=dict(l=0, r=0, t=25, b=0), height=400, hovermode="x unified",
                            xaxis_title=_["axis_x"], yaxis_title=_["axis_gex"],
                            yaxis=dict(showgrid=True, gridcolor="#1F2227")
                        )
                        st.plotly_chart(fig_gex, use_container_width=True, config={"displayModeBar": False})

                    st.markdown("---")
                    st.markdown(f'<div class="opt-sec-label">{_["skew_chart_h"]}</div>', unsafe_allow_html=True)
                    c_iv = calls_z[calls_z["impliedVolatility"] > 0.01]
                    p_iv = puts_z[puts_z["impliedVolatility"] > 0.01]
                    fig_iv = go.Figure()
                    if not c_iv.empty:
                        fig_iv.add_trace(go.Scatter(x=c_iv["strike"], y=c_iv["impliedVolatility"] * 100.0, mode="lines+markers", name="Call IV (%)", line=dict(color="#26A69A", width=2)))
                    if not p_iv.empty:
                        fig_iv.add_trace(go.Scatter(x=p_iv["strike"], y=p_iv["impliedVolatility"] * 100.0, mode="lines+markers", name="Put IV (%)", line=dict(color="#EF5350", width=2)))
                    if spot_price:
                        fig_iv.add_vline(x=spot_price, line_width=1.5, line_dash="dash", line_color="#FFFFFF")
                    fig_iv.update_layout(
                        template="plotly_dark", paper_bgcolor="#0D0F12", plot_bgcolor="#0D0F12",
                        margin=dict(l=0, r=0, t=15, b=0), height=360, hovermode="x unified",
                        xaxis_title=_["axis_x"], yaxis_title=_["axis_iv"],
                        yaxis=dict(showgrid=True, gridcolor="#1F2227", ticksuffix="%")
                    )
                    st.plotly_chart(fig_iv, use_container_width=True, config={"displayModeBar": False})

                # --- TAB 3: UNUSUAL OPTIONS ACTIVITY ---
                with tab_uoa:
                    st.markdown(f'<div class="opt-sec-label">{_["uoa_h"]}</div>', unsafe_allow_html=True)
                    st.caption(_["uoa_desc"])

                    if uoa.empty:
                        st.info(_["uoa_empty"])
                    else:
                        uoa_disp = uoa[["Type", "strike", "volume", "openInterest", "Vol/OI", "mid", "Premium ($)", "impliedVolatility"]].copy()
                        uoa_disp.columns = ["Typ", "Strike", "Volume", "Open Interest", "Vol / OI", "Mid Cena", "Prémium ($)", "IV"] if current_lang == "CZ" else ["Type", "Strike", "Volume", "Open Interest", "Vol / OI", "Mid Price", "Premium ($)", "IV"]
                        fmt_uoa = {
                            "Strike": "${:,.2f}", "Volume": "{:,.0f}", "Open Interest": "{:,.0f}",
                            "Vol / OI": "{:.2f}x", uoa_disp.columns[5]: "${:,.2f}",
                            uoa_disp.columns[6]: "${:,.0f}", "IV": "{:.1%}"
                        }
                        st.dataframe(uoa_disp.style.format(fmt_uoa), use_container_width=True, hide_index=True)

                # --- TAB 4: AI ANALÝZA OPČNÍHO TOKU + ARCHIV ---
                with tab_ai:
                    if not api_key or not selected_model:
                        st.warning(_["ai_no_key"])
                    else:
                        top_pos_gex = df_gex.sort_values("net_gex", ascending=False).head(3)[["strike", "net_gex"]].to_dict("records") if not df_gex.empty else []
                        top_neg_gex = df_gex.sort_values("net_gex", ascending=True).head(3)[["strike", "net_gex"]].to_dict("records") if not df_gex.empty else []
                        top_uoa_list = [
                            f"{r['Type']} ${r['strike']:.1f} | Vol {int(r['volume'])} vs OI {int(r['openInterest'])} | Prem ${r['Premium ($)']:.0f} | IV {r['impliedVolatility']*100:.1f}%"
                            for _, r in uoa.head(6).iterrows()
                        ] if not uoa.empty else []

                        opt_context = {
                            "ticker": final_tick,
                            "expiration": selected_exp,
                            "dte_days": dte_days,
                            "spot_price": round(spot_price, 2) if spot_price else None,
                            "expected_move_usd": round(em_usd, 2) if em_usd else None,
                            "expected_move_pct": round(em_pct, 2) if em_pct else None,
                            "put_call_ratio": round(pcr_val, 2) if pcr_val else None,
                            "call_wall": call_wall_strike,
                            "put_wall": put_wall_strike,
                            "max_pain": max_pain_strike,
                            "net_gex_total_M_usd": round(net_gex_total_m, 2),
                            "top_positive_gex_strikes": top_pos_gex,
                            "top_negative_gex_strikes": top_neg_gex,
                            "top_unusual_activity": top_uoa_list
                        }
                        opt_json_str = json.dumps(opt_context, ensure_ascii=False)

                        if st.button(_["ai_gen_btn"], type="primary", use_container_width=True):
                            now_dt = datetime.now(ZoneInfo("Europe/Prague"))
                            datum_str = now_dt.strftime("%d. %m. %Y %H:%M")
                            lang_instr = "výhradně spisovnou, přirozenou češtinou bez omáček" if current_lang == "CZ" else "in clean, concise institutional English"
                            prompt_opt = f"""Jsi seniorní kvantitativní opční analytik (styl SpotGamma / institutional derivatives desk).
Vypracuj hutný a akční rozbor opčního řetězce pro **{final_tick}** (expirace **{selected_exp}**, DTE {dte_days} dnů) {lang_instr}. Začni rovnou bodem 1.

PŘÍSNÁ PRAVIDLA:
- Používej výhradně čísla z přiloženého JSONu. Nikdy si nevymýšlej vlastní ceny ani striky.
- Rozsah cca 350–450 slov.

STRUKTURA VÝSTUPU:
1. **GAMMA REŽIM & OČEKÁVANÁ VOLATILITA**
   - Zhodnoť Net GEX ({net_gex_total_m:+.2f} M USD), zda dealeři tlumí nebo akcelerují pohyb, a porovnej s Expected Move.
2. **KLÍČOVÉ CENOVÉ ÚROVNĚ (ZDI & MAGNETY)**
   - Rozeber přesnou pozici Spot ceny vůči Call Wall, Put Wall a Max Pain — kde leží nejbližší support/rezistence a kde hrozí akcelerace při průrazu.
3. **SMART MONEY FLOW & NEOBVYKLÁ AKTIVITA**
   - Vyhodnoť Put/Call Ratio a případné čerstvé UOA kontrakty (Vol > OI) včetně dolarového prémia.
4. **AKČNÍ ZÁVĚR PRO SWINGOVÉHO / POZIČNÍHO OBCHODNÍKA**
   - 2–3 konkrétní body, jak s těmito úrovněmi pracovat při časování vstupu nebo řízení rizika.

SUROVÁ OPČNÍ DATA:
{opt_json_str}"""
                            with st.spinner(_["ai_spin"]):
                                try:
                                    memo_txt = call_llm_api([{"role": "user", "content": prompt_opt}], api_key, model_provider, selected_model, temperature=0.2, timeout=35, max_tokens=1600)
                                    rep_id = f"{now_dt.strftime('%Y%m%d_%H%M%S')}_OPT_{final_tick}"
                                    st.session_state.opt_ai_memo = {
                                        "id": rep_id,
                                        "datum": datum_str,
                                        "ticker": final_tick,
                                        "exp": selected_exp,
                                        "hlavni_nadpis": f"Opční AI Rozbor: {final_tick} (Exp: {selected_exp})",
                                        "obsah": memo_txt,
                                        "chat": []
                                    }
                                    st.session_state.opt_ai_saved_id = None
                                    st.session_state.opt_ai_chat = []
                                except Exception as e:
                                    st.error(f"AI Error: {e}")

                        if st.session_state.opt_ai_memo:
                            mo = st.session_state.opt_ai_memo
                            with st.container(border=True):
                                st.markdown(
                                    f'<div class="opt-memo-meta">{mo["datum"]}  ·  AI OPČNÍ ROZBOR  ·  {mo["ticker"]} ({mo["exp"]})</div>',
                                    unsafe_allow_html=True
                                )
                                st.markdown(mo["obsah"])

                            saved_chat_len = len(mo.get("chat", []))
                            curr_chat_len = len(st.session_state.opt_ai_chat)
                            has_unsaved_chat = (st.session_state.opt_ai_saved_id == mo["id"] and curr_chat_len != saved_chat_len)

                            ca1, ca2 = st.columns([4, 1.2])
                            with ca1:
                                if st.session_state.opt_ai_saved_id == mo["id"] and not has_unsaved_chat:
                                    st.info(_["ai_already_saved"])
                                else:
                                    btn_lbl = (
                                        f"Aktualizovat Analýzu + Chat ({curr_chat_len} zpráv) na GitHub"
                                        if has_unsaved_chat else _["ai_save"]
                                    )
                                    if st.button(btn_lbl, key="save_opt_ai_btn"):
                                        arch = load_opt_archive()
                                        mo["chat"] = list(st.session_state.opt_ai_chat)
                                        idx_ex = next((i for i, x in enumerate(arch) if x.get("id") == mo["id"]), None)
                                        if idx_ex is not None:
                                            arch[idx_ex] = mo
                                        else:
                                            arch.insert(0, mo)
                                        save_opt_archive(arch, commit_msg=f"Options AI: Uložen rozbor {mo['ticker']} ({mo['exp']})")
                                        st.session_state.opt_ai_memo = mo
                                        st.session_state.opt_ai_saved_id = mo["id"]
                                        st.success(_["ai_saved_ok"])
                            with ca2:
                                if st.button(_["ai_hide"], use_container_width=True, key="hide_opt_ai_btn"):
                                    st.session_state.opt_ai_memo = None
                                    st.session_state.opt_ai_saved_id = None
                                    st.rerun()

                        c_ch1, c_ch2 = st.columns([5, 1.2])
                        c_ch1.markdown(f'<div class="opt-sec-label">{_["ai_chat_h"]}</div>', unsafe_allow_html=True)
                        if st.session_state.opt_ai_chat:
                            if c_ch2.button(_["ai_clr_chat"], use_container_width=True, key="clr_opt_chat"):
                                st.session_state.opt_ai_chat = []
                                st.rerun()

                        for msg in st.session_state.opt_ai_chat:
                            with st.chat_message(msg["role"]):
                                st.markdown(msg["content"])

                        if q_opt := st.chat_input(_["ai_chat_ph"], key="opt_ai_chat_in"):
                            st.session_state.opt_ai_chat.append({"role": "user", "content": q_opt})
                            with st.chat_message("user"):
                                st.markdown(q_opt)
                            with st.chat_message("assistant"):
                                with st.spinner(_["ai_spin"]):
                                    lang_rep = "Odpovídej čistou češtinou, věcně a s přesnými čísly." if current_lang == "CZ" else "Answer in clean, concise English with exact numbers."
                                    msgs = [{"role": "system", "content": f"Jsi Senior Derivatives / Options Quant Analyst. Máš přesná data opčního řetězce: {opt_json_str}. {lang_rep}"}]
                                    for m in st.session_state.opt_ai_chat[-6:-1]:
                                        msgs.append({"role": m["role"], "content": m["content"]})
                                    msgs.append({"role": "user", "content": q_opt})
                                    try:
                                        ans = call_llm_api(msgs, api_key, model_provider, selected_model, temperature=0.2, timeout=30, max_tokens=1000)
                                    except Exception as e:
                                        ans = f"AI Error ({e})."
                                    st.markdown(ans)
                            if not ans.startswith("AI Error"):
                                st.session_state.opt_ai_chat.append({"role": "assistant", "content": ans})
                                st.rerun()

                        # --- ARCHIV ULOŽENÝCH OPČNÍCH ANALÝZ ---
                        all_opt_arch = load_opt_archive()
                        if all_opt_arch:
                            st.markdown("---")
                            st.markdown(f'<div class="opt-sec-label">{_["ai_saved_list"]} · {len(all_opt_arch)}</div>', unsafe_allow_html=True)
                            for sm in all_opt_arch:
                                chat_cnt = len(sm.get("chat", []))
                                chat_tag = f" · {chat_cnt} zpráv" if chat_cnt > 0 else ""
                                sc1, sc2, sc3 = st.columns([5, 1, 1])
                                sc1.markdown(f"`{sm.get('datum', '')}` · **{sm.get('hlavni_nadpis', '')}**{chat_tag}")
                                if sc2.button(_["ai_load"], key=f"load_opt_{sm.get('id')}", use_container_width=True):
                                    st.session_state.opt_ai_memo = sm
                                    st.session_state.opt_ai_saved_id = sm.get("id")
                                    st.session_state.opt_ai_chat = list(sm.get("chat", []))
                                    st.rerun()
                                if sc3.button(_["ai_del"], key=f"del_opt_{sm.get('id')}", use_container_width=True):
                                    new_arch = [r for r in all_opt_arch if r.get("id") != sm.get("id")]
                                    save_opt_archive(new_arch, commit_msg=f"Options AI: Smazán rozbor {sm.get('ticker', '')}")
                                    if st.session_state.opt_ai_memo and st.session_state.opt_ai_memo.get("id") == sm.get("id"):
                                        st.session_state.opt_ai_memo = None
                                        st.session_state.opt_ai_chat = []
                                    st.rerun()

                # --- TAB 5: SUROVÝ ŘETĚZEC ---
                with tab_raw:
                    cols_show = ["strike", "lastPrice", "bid", "ask", "volume", "openInterest", "impliedVolatility", "delta", "gamma"]
                    fmt_raw = {
                        "strike": "${:.2f}", "lastPrice": "${:.2f}", "bid": "${:.2f}", "ask": "${:.2f}",
                        "volume": "{:,.0f}", "openInterest": "{:,.0f}", "impliedVolatility": "{:.2%}",
                        "delta": "{:.3f}", "gamma": "{:.4f}"
                    }
                    if not calls.empty:
                        st.markdown(f'<div class="opt-sec-label">{_["raw_call"]}</div>', unsafe_allow_html=True)
                        st.dataframe(calls[cols_show].style.format(fmt_raw), use_container_width=True, hide_index=True)

                    if not puts.empty:
                        st.markdown(f'<div class="opt-sec-label">{_["raw_put"]}</div>', unsafe_allow_html=True)
                        st.dataframe(puts[cols_show].style.format(fmt_raw), use_container_width=True, hide_index=True)

            except Exception as e:
                st.error(f"{_['err_load']} {str(e)}")