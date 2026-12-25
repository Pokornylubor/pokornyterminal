import streamlit as st
import pandas as pd
import requests
import json
import os
import sys
import re
import random
import subprocess
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
import plotly.graph_objects as go

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | KONGRES", layout="wide", initial_sidebar_state="collapsed")

# --- DIRECTORY MANAGEMENT ---
aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
CONGRESS_ARCHIVE_FILE = os.path.join(hlavni_slozka, "congress_ai_archive.json")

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
.cong-sec-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 18px 0 10px 0;
}
.cong-regime-bar {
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
.cong-memo-meta {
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
        "title": "OBCHODY KONGRESU & POLITIKŮ (STOCK ACT)",
        "desc": "SLEDOVÁNÍ HLÁŠENÝCH OBCHODŮ ČLENŮ KONGRESU USA (SNĚMOVNA & SENÁT), PRODLEVA HLÁŠENÍ, PRŮNIK S PORTFOLIEM A AI ROZBOR.",
        "help_title": "NÁPOVĚDA & VYSVĚTLIVKY (JAK ČÍST STOCK ACT)",
        "help_text": """
- **STOCK Act (45denní lhůta):** Američtí senátoři a kongresmani mají zákonnou povinnost nahlásit své akciové obchody nad $1,000 do 45 dnů (někteří hlásí i opožděně). Sleduj vždy sloupec **Prodleva**.
- **Odhad objemu (Midpoint $):** Hlášení uvádějí pouze dolarové pásmo (např. `$15,001 – $50,000`). Pro výpočet grafů a čistého toku používá terminál střed tohoto pásma.
- **Hromadné dávky:** Pokud politik podá najednou desítky/stovky starých obchodů (typicky audit nebo oprava), terminál je ve výchozím stavu odfiltruje, aby ti nerozbily grafy.
- **Rozsah dat:** Základní přehled stahuje až 3 000 posledních hlášení napříč Sněmovnou i Senátem. Ve výchozím stavu jsou odfiltrovány dluhopisy bez tickeru.
        """,
        "loading": "STAHOVÁNÍ HLÁŠENÍ KONGRESU (STOCK ACT)...",
        "err_api_load": "Nepodařilo se načíst data z Capitol Trades ani ze záložního Bargo API. Zkuste obnovit za chvíli.",
        "refresh_btn": "Obnovit data",
        "src_lbl": "Zdroj dat:",
        "f_tick_cust": "VLASTNÍ TICKER",
        "f_tick_ph": "Vyhledat...",
        "f_tick_db": "DATABÁZE",
        "f_db_ph": "Vybrat...",
        "f_pol": "POLITIK",
        "f_pol_all": "Všichni politici",
        "f_chamber": "KOMORA",
        "f_party": "STRANA",
        "f_type": "TYP OBCHODU",
        "f_sort": "ŘAZENÍ",
        "sort_disc": "Podle nahlášení",
        "sort_tx": "Podle data obchodu",
        "sort_vol": "Podle objemu ($)",
        "f_max_lag": "MAX. PRODLEVA",
        "f_hide_bulk": "Skrýt hromadné dávky (>50/den)",
        "f_only_wl": "Pouze Portfolio & Watchlist",
        "f_only_tkr": "Pouze akcie & ETF (s tickerem)",
        "f_deep_btn": "Stáhnout historii tickeru",
        "bulk_warn": "Detekovány hromadné dávky ({cnt} řádků nad limitem >50 obchodů/politik/den). Pro zobrazení celého výpisu vypni „Skrýt hromadné dávky“.",
        "all": "Vše",
        "buy": "NÁKUP",
        "sell": "PRODEJ",
        "other": "OSTATNÍ",
        "m_buys": "Odhad nákupů ($)",
        "m_sells": "Odhad prodejů ($)",
        "m_net": "Čistý tok Kongresu ($)",
        "m_cnt": "Obchody / Politici",
        "m_pol_unit": "politiků",
        "m_lag": "Prům. prodleva hlášení",
        "net_flow_lbl": "ČISTÝ TOK",
        "default_scope": "KONGRES USA",
        "reg_bull": "ČISTÁ AKUMULACE KONGRESU (Nákupy převažují nad prodeji)",
        "reg_bear": "ČISTÁ DISTRIBUCE KONGRESU (Prodeje převažují nad nákupy)",
        "reg_neut": "VYVÁŽENÁ AKTIVITA",
        "tab_over": "PŘEHLED & TRANSAKCE",
        "tab_stats": "PRŮNIK S PORTFOLIEM & POLITICI",
        "tab_ai": "AI ANALÝZA KONGRESU",
        "chart_top": "TOP TICKERY PODLE ODHADU OBJEMU (NÁKUPY VS. PRODEJE V USD)",
        "chart_party": "TOK KAPITÁLU PODLE STRANY & KOMORY (USD)",
        "tbl_h": "DETAILNÍ HLÁŠENÍ STOCK ACT",
        "no_matches": "Žádné obchody neodpovídají zadaným filtrům.",
        "no_matches_tip": "Tip: Klikněte na '{btn}: {tkr}' výše pro vyhledání starších hlášení nebo uvolněte filtr prodlevy/dávek.",
        "wl_overlap_h": "PRŮNIK S TVÝM PORTFOLIEM A WATCHLISTEM",
        "wl_overlap_empty": "V aktuálně stažených datech nebyl nalezen žádný obchod na tickerech z tvého portfolia/watchlistu.",
        "top_pol_h": "NEJAKTIVNĚJŠÍ POLITICI (PODLE POČTU A ODHADU OBJEMU)",
        "ai_no_key": "Pro AI analýzu nastavte GROQ_API_KEY v Secrets a vyberte model v Nastavení.",
        "ai_gen_btn": "Vygenerovat AI rozbor aktuálně vyfiltrovaných obchodů",
        "ai_spin": "AI vyhodnocuje sektorovou koncentraci, shodu stran, prodlevu hlášení a klíčové politiky...",
        "ai_save": "Uložit do congress_ai_archive.json (GitHub)",
        "ai_saved_ok": "Analýza uložena do archivu a synchronizována na GitHub.",
        "ai_already_saved": "Tato analýza je již uložená.",
        "ai_hide": "Skrýt analýzu",
        "ai_saved_list": "ULOŽENÉ AI ANALÝZY KONGRESU",
        "ai_memo_tag": "AI ROZBOR KONGRESU",
        "ai_load": "Načíst",
        "ai_del": "Smazat",
        "ai_chat_h": "KONZULTACE S AI NAD OBCHODY KONGRESU",
        "ai_chat_ph": "Zeptejte se na konkrétního politika, sektor, prodlevu nebo shodu obou stran...",
        "ai_clr_chat": "Nový chat"
    },
    "EN": {
        "title": "CONGRESS & POLITICIANS TRACKER (STOCK ACT)",
        "desc": "TRACKING U.S. HOUSE & SENATE STOCK ACT DISCLOSURES, REPORTING LAG, PORTFOLIO OVERLAP & AI BRIEF.",
        "help_title": "GUIDE & GLOSSARY (HOW TO READ STOCK ACT)",
        "help_text": """
- **STOCK Act (45-Day Window):** U.S. Senators and Representatives must disclose stock trades over $1,000 within 45 days (late filings happen often). Always check the **Lag** column.
- **Estimated Volume (Midpoint $):** Disclosures report dollar ranges (e.g. `$15,001 – $50,000`). The terminal uses range midpoints to aggregate net flows and charts.
- **Bulk Dumps:** When a politician files dozens/hundreds of old trades at once (typically audits or amendments), the terminal filters them out by default so charts stay readable.
- **Dataset Scope:** The main feed loads up to 3,000 latest disclosures across House and Senate. Non-ticker bonds are filtered out by default.
        """,
        "loading": "DOWNLOADING CONGRESSIONAL DISCLOSURES (STOCK ACT)...",
        "err_api_load": "Could not load data from Capitol Trades or Bargo API fallback. Try refreshing shortly.",
        "refresh_btn": "Refresh Data",
        "src_lbl": "Data source:",
        "f_tick_cust": "CUSTOM TICKER",
        "f_tick_ph": "Search...",
        "f_tick_db": "DATABASE",
        "f_db_ph": "Select...",
        "f_pol": "POLITICIAN",
        "f_pol_all": "All politicians",
        "f_chamber": "CHAMBER",
        "f_party": "PARTY",
        "f_type": "TRADE TYPE",
        "f_sort": "SORT BY",
        "sort_disc": "Disclosed Date",
        "sort_tx": "Trade Date",
        "sort_vol": "Est. Volume ($)",
        "f_max_lag": "MAX LAG",
        "f_hide_bulk": "Hide bulk dumps (>50/day)",
        "f_only_wl": "Portfolio & Watchlist only",
        "f_only_tkr": "Stocks & ETFs only (with ticker)",
        "f_deep_btn": "Fetch ticker history",
        "bulk_warn": "Bulk dumps detected ({cnt} rows above >50 trades/politician/day). Uncheck 'Hide bulk dumps' to view all rows.",
        "all": "All",
        "buy": "BUY",
        "sell": "SELL",
        "other": "OTHER",
        "m_buys": "Est. Buys ($)",
        "m_sells": "Est. Sells ($)",
        "m_net": "Net Congress Flow ($)",
        "m_cnt": "Trades / Politicians",
        "m_pol_unit": "politicians",
        "m_lag": "Avg Reporting Lag",
        "net_flow_lbl": "NET FLOW",
        "default_scope": "US CONGRESS",
        "reg_bull": "NET CONGRESSIONAL ACCUMULATION (Buys outweigh sells)",
        "reg_bear": "NET CONGRESSIONAL DISTRIBUTION (Sells outweigh buys)",
        "reg_neut": "BALANCED ACTIVITY",
        "tab_over": "OVERVIEW & TRADES",
        "tab_stats": "PORTFOLIO OVERLAP & POLITICIANS",
        "tab_ai": "AI CONGRESS ANALYSIS",
        "chart_top": "TOP TICKERS BY ESTIMATED VOLUME (BUYS VS. SELLS IN USD)",
        "chart_party": "CAPITAL FLOW BY PARTY & CHAMBER (USD)",
        "tbl_h": "DETAILED STOCK ACT DISCLOSURES",
        "no_matches": "No trades match the selected filters.",
        "no_matches_tip": "Tip: Click '{btn}: {tkr}' above to search older disclosures or relax lag/bulk filters.",
        "wl_overlap_h": "OVERLAP WITH YOUR PORTFOLIO & WATCHLIST",
        "wl_overlap_empty": "No trades found in the current dataset for tickers in your portfolio/watchlist.",
        "top_pol_h": "MOST ACTIVE POLITICIANS (BY COUNT & ESTIMATED VOLUME)",
        "ai_no_key": "Configure GROQ_API_KEY in Secrets and select a model in Settings.",
        "ai_gen_btn": "Generate AI Analysis of Filtered Congressional Trades",
        "ai_spin": "AI is analyzing sector concentration, bipartisan signals, reporting lags & key politicians...",
        "ai_save": "Save to congress_ai_archive.json (GitHub)",
        "ai_saved_ok": "Analysis saved to archive and synced to GitHub.",
        "ai_already_saved": "This analysis is already saved.",
        "ai_hide": "Hide analysis",
        "ai_saved_list": "SAVED CONGRESS AI ANALYSES",
        "ai_memo_tag": "AI CONGRESS ANALYSIS",
        "ai_load": "Load",
        "ai_del": "Delete",
        "ai_chat_h": "AI CONSULTATION ON CONGRESSIONAL TRADES",
        "ai_chat_ph": "Ask about a politician, sector cluster, lag, or bipartisan overlap...",
        "ai_clr_chat": "Clear chat"
    }
}
_ = t.get(current_lang, t["CZ"])

c_hdr1, c_hdr2 = st.columns([5.2, 1])
c_hdr1.title(_["title"])
c_hdr1.caption(_["desc"])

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

def load_congress_archive():
    if os.path.exists(CONGRESS_ARCHIVE_FILE):
        try:
            with open(CONGRESS_ARCHIVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    return d
        except Exception:
            pass
    return []

def save_congress_archive(arch_list, commit_msg="Congress AI: Aktualizace archivu"):
    with open(CONGRESS_ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(arch_list, f, indent=4, ensure_ascii=False)
    git_sync_file(CONGRESS_ARCHIVE_FILE, commit_msg)

def load_watchlist_data():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"portfolio": [], "watchlist": [], "settings": {}}

app_data = load_watchlist_data()
portfolio_tickers = [str(x).upper() for x in app_data.get("portfolio", [])]
watchlist_tickers = [str(x).upper() for x in app_data.get("watchlist", [])]
my_tickers = list(dict.fromkeys(portfolio_tickers + watchlist_tickers))
saved_settings = app_data.get("settings", {})

api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
bargo_api_key = str(st.secrets.get("BARGO_API_KEY", "")).strip() if "BARGO_API_KEY" in st.secrets else ""
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

for k, v in [("cong_ai_memo", None), ("cong_ai_saved_id", None), ("cong_ai_chat", [])]:
    if k not in st.session_state:
        st.session_state[k] = v

# --- LLM API ---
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

# --- NORMALIZATION HELPERS ---
def normalize_name(val):
    return re.sub(r"\s+", " ", str(val or "").strip())

def value_to_stock_act_bracket(val):
    try:
        v = float(val)
    except Exception:
        return "N/A"
    if v <= 0:
        return "N/A"
    if v <= 1_000:
        return "$1 – $1,000"
    if v <= 15_000:
        return "$1,001 – $15,000"
    if v <= 50_000:
        return "$15,001 – $50,000"
    if v <= 100_000:
        return "$50,001 – $100,000"
    if v <= 250_000:
        return "$100,001 – $250,000"
    if v <= 500_000:
        return "$250,001 – $500,000"
    if v <= 1_000_000:
        return "$500,001 – $1,000,000"
    if v <= 5_000_000:
        return "$1,000,001 – $5,000,000"
    if v <= 25_000_000:
        return "$5,000,001 – $25,000,000"
    if v <= 50_000_000:
        return "$25,000,001 – $50,000,000"
    return ">$50,000,000"

def estimate_midpoint_usd(range_str, fallback_val=None):
    if fallback_val is not None:
        try:
            fv = float(fallback_val)
            if fv > 0:
                return fv
        except Exception:
            pass
    if not range_str:
        return 0.0
    s = str(range_str).replace(",", "")
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    if not nums:
        return 0.0
    vals = []
    for n in nums:
        v = float(n)
        if "m" in s.lower() and v < 100:
            v *= 1_000_000
        elif "k" in s.lower() and v < 1000:
            v *= 1_000
        vals.append(v)
    if len(vals) >= 2:
        return (vals[0] + vals[1]) / 2.0
    return vals[0]

def norm_trade_type(val):
    v = str(val or "").lower().strip()
    if any(k in v for k in ("buy", "purchase", "p -")):
        return "BUY"
    if any(k in v for k in ("sell", "sale", "s -")):
        return "SELL"
    return "OTHER"

def norm_party(val):
    v = str(val or "").lower().strip()
    if v.startswith("d"):
        return "Democrat"
    if v.startswith("r"):
        return "Republican"
    if v.startswith("i"):
        return "Independent"
    return "Other"

def norm_chamber(val):
    v = str(val or "").lower().strip()
    if "sen" in v:
        return "Senate"
    if "hou" in v or "rep" in v:
        return "House"
    return "Congress"

def clean_ticker(val):
    if not val:
        return ""
    s = str(val).upper().strip()
    if ":" in s:
        s = s.split(":")[0]
    s = re.sub(r"[^A-Z0-9.\-]", "", s)
    if not s or s in ("NONE", "N/A", "NULL", "--") or not re.search(r"[A-Z]", s) or len(s) > 6:
        return ""
    return s

def compute_lag_days(tx_dt_str, disc_dt_str, raw_gap=None):
    if raw_gap is not None:
        try:
            return max(0, int(float(raw_gap)))
        except Exception:
            pass
    try:
        d1 = pd.to_datetime(tx_dt_str, errors="coerce")
        d2 = pd.to_datetime(disc_dt_str, errors="coerce")
        if pd.notna(d1) and pd.notna(d2):
            return max(0, int((d2 - d1).days))
    except Exception:
        pass
    return None

def parse_bargo_records(raw_list):
    rows = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        tkr = clean_ticker(item.get("ticker") or item.get("symbol"))
        member = item.get("member") or item.get("politician") or item.get("representative") or "Unknown"
        if isinstance(member, dict):
            member = member.get("name") or f"{member.get('first_name', '')} {member.get('last_name', '')}".strip()
        member = normalize_name(member) or "Unknown"
        chamber = norm_chamber(item.get("chamber"))
        party = norm_party(item.get("party"))
        state = str(item.get("state") or "").upper().strip()
        tx_type = norm_trade_type(item.get("type") or item.get("transaction_type"))
        amt_range = item.get("amount_range") or item.get("amount") or "N/A"
        est_usd = estimate_midpoint_usd(amt_range, item.get("amount_midpoint") or item.get("value"))
        tx_date = str(item.get("transaction_date") or item.get("tx_date") or "")[:10]
        disc_date = str(item.get("disclosure_date") or item.get("filed_date") or item.get("pub_date") or "")[:10]
        lag = compute_lag_days(tx_date, disc_date, item.get("reporting_lag_days") or item.get("filing_delay_days"))
        asset_desc = item.get("asset_description") or item.get("asset") or item.get("company") or tkr or "—"
        perf = item.get("return_pct") or item.get("performance_pct") or item.get("excess_return_pct")
        try:
            perf_val = float(perf) if perf is not None else None
        except Exception:
            perf_val = None
        tx_id = str(item.get("id") or item.get("tx_id") or "")

        rows.append({
            "TxId": tx_id,
            "Ticker": tkr,
            "Asset": str(asset_desc)[:55],
            "Politician": member,
            "Party": party,
            "Chamber": chamber,
            "State": state,
            "TypeKey": tx_type,
            "AmountRange": str(amt_range),
            "EstUSD": est_usd,
            "TxDate": tx_date,
            "DiscDate": disc_date,
            "LagDays": lag,
            "PerfPct": perf_val
        })
    return rows

def parse_capitol_records(raw_list):
    rows = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        pol = item.get("politician") or {}
        issuer = item.get("issuer") or {}
        asset = item.get("asset") or {}

        tkr = clean_ticker(
            issuer.get("issuerTicker")
            or asset.get("assetTicker")
            or item.get("ticker")
        )

        issuer_name = str(
            issuer.get("issuerName")
            or issuer.get("name")
            or asset.get("assetName")
            or asset.get("name")
            or asset.get("instrument")
            or item.get("issuerName")
            or item.get("assetDescription")
            or ""
        ).strip()
        asset_type = str(asset.get("assetType") or "").replace("-", " ").strip().title()
        if issuer_name and asset_type and asset_type.lower() not in ("stock", "stocks", "equity"):
            asset_desc = f"{issuer_name} ({asset_type})"
        else:
            asset_desc = issuer_name or asset_type or tkr or "—"

        fname = pol.get("firstName", "")
        lname = pol.get("lastName", "")
        member = normalize_name(f"{fname} {lname}".strip() or pol.get("name") or "Unknown")
        party = norm_party(pol.get("party") or item.get("party"))
        chamber = norm_chamber(item.get("chamber") or pol.get("chamber"))
        state = str(pol.get("_stateId") or pol.get("state") or "").upper().strip()
        tx_type = norm_trade_type(item.get("txType"))

        raw_val = item.get("value")
        if raw_val is not None:
            try:
                est_usd = float(raw_val)
            except Exception:
                est_usd = 0.0
            amt_range = value_to_stock_act_bracket(est_usd)
        else:
            est_usd = 0.0
            amt_range = "N/A"

        tx_date = str(item.get("txDate") or "")[:10]
        disc_date = str(item.get("pubDate") or "")[:10]
        lag = compute_lag_days(tx_date, disc_date, item.get("reportingGap"))
        tx_id = str(item.get("_txId") or item.get("id") or "")

        rows.append({
            "TxId": tx_id,
            "Ticker": tkr,
            "Asset": asset_desc[:55],
            "Politician": member,
            "Party": party,
            "Chamber": chamber,
            "State": state,
            "TypeKey": tx_type,
            "AmountRange": amt_range,
            "EstUSD": est_usd,
            "TxDate": tx_date,
            "DiscDate": disc_date,
            "LagDays": lag,
            "PerfPct": None
        })
    return rows

def _fetch_capitol_page(page_num):
    headers = {"User-Agent": random.choice(USER_AGENTS), "Accept": "application/json"}
    try:
        url = f"https://bff.capitoltrades.com/trades?page={page_num}&pageSize=100"
        r = requests.get(url, headers=headers, timeout=12)
        if r.status_code == 200:
            data_list = r.json().get("data", [])
            if data_list:
                return parse_capitol_records(data_list)
    except Exception:
        pass
    return []

def deduplicate_trades(df):
    if df.empty:
        return df
    has_id = df["TxId"].notna() & (df["TxId"].astype(str).str.strip() != "")
    df_with_id = df[has_id].drop_duplicates(subset=["TxId"])
    df_no_id = df[~has_id].drop_duplicates(
        subset=["DiscDate", "TxDate", "Politician", "Ticker", "Asset", "TypeKey", "AmountRange"]
    )
    return pd.concat([df_with_id, df_no_id], ignore_index=True)

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_congress_trades(bargo_key="", ticker_query=None):
    headers = {"User-Agent": random.choice(USER_AGENTS), "Accept": "application/json"}

    if ticker_query:
        try:
            b_headers = dict(headers)
            limit_val = 250 if bargo_key else 100
            if bargo_key:
                b_headers["X-Api-Key"] = bargo_key
            url = f"https://www.bargo.ai/free-apis/congress/v1/trades/{ticker_query.upper()}?limit={limit_val}"
            r = requests.get(url, headers=b_headers, timeout=10)
            if r.status_code == 200:
                payload = r.json()
                raw_trades = payload.get("trades") if isinstance(payload, dict) else payload
                if not raw_trades and isinstance(payload, dict):
                    raw_trades = payload.get("data", [])
                if raw_trades:
                    rows = parse_bargo_records(raw_trades)
                    if rows:
                        df_b = deduplicate_trades(pd.DataFrame(rows)).sort_values("DiscDate", ascending=False).reset_index(drop=True)
                        return df_b, "Bargo Congress API (bargo.ai)"
        except Exception:
            pass

    all_rows = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = [ex.submit(_fetch_capitol_page, p) for p in range(1, 31)]
        for fut in as_completed(futures):
            all_rows.extend(fut.result())

    if all_rows:
        df_cap = deduplicate_trades(pd.DataFrame(all_rows)).sort_values("DiscDate", ascending=False).reset_index(drop=True)
        if ticker_query:
            df_cap = df_cap[df_cap["Ticker"] == ticker_query.upper()]
        return df_cap, "Capitol Trades Feed (3000)"

    try:
        b_headers = dict(headers)
        limit_val = 250 if bargo_key else 100
        if bargo_key:
            b_headers["X-Api-Key"] = bargo_key
        url = f"https://www.bargo.ai/free-apis/congress/v1/trades?limit={limit_val}"
        r = requests.get(url, headers=b_headers, timeout=10)
        if r.status_code == 200:
            payload = r.json()
            raw_trades = payload.get("trades") if isinstance(payload, dict) else payload
            if not raw_trades and isinstance(payload, dict):
                raw_trades = payload.get("data", [])
            if raw_trades:
                rows = parse_bargo_records(raw_trades)
                if rows:
                    df_b = deduplicate_trades(pd.DataFrame(rows)).sort_values("DiscDate", ascending=False).reset_index(drop=True)
                    if ticker_query:
                        df_b = df_b[df_b["Ticker"] == ticker_query.upper()]
                    return df_b, "Bargo Congress API (bargo.ai)"
    except Exception:
        pass

    return pd.DataFrame(), None

with c_hdr2:
    st.markdown('<div style="padding-top:22px;"></div>', unsafe_allow_html=True)
    if st.button(_["refresh_btn"], use_container_width=True):
        fetch_congress_trades.clear()
        st.rerun()

with st.expander(_["help_title"], expanded=False):
    st.markdown(_["help_text"])

st.markdown("---")

with st.spinner(_["loading"]):
    df_base, source_name = fetch_congress_trades(bargo_key=bargo_api_key)

if df_base.empty:
    st.error(_["err_api_load"])
    st.stop()

# --- FILTERS BAR ---
f1, f2, f3, f4, f5, f6, f7 = st.columns([1.1, 1.1, 1.4, 0.85, 0.85, 0.85, 1.05])
custom_tick = f1.text_input(_["f_tick_cust"], placeholder=_["f_tick_ph"]).upper().strip()
db_tick = f2.selectbox(_["f_tick_db"], my_tickers, index=None, placeholder=_["f_db_ph"])
target_ticker = custom_tick if custom_tick else db_tick

all_pols = sorted([p for p in df_base["Politician"].dropna().unique() if p and p != "Unknown"])
sel_pol = f3.selectbox(_["f_pol"], [_["f_pol_all"]] + all_pols)
sel_chamber = f4.selectbox(_["f_chamber"], [_["all"], "House", "Senate"])
sel_party = f5.selectbox(_["f_party"], [_["all"], "Democrat", "Republican"])
max_lag_opt = f6.selectbox(_["f_max_lag"], ["ALL", "60d", "180d", "365d"], index=0)
sel_sort = f7.selectbox(_["f_sort"], [_["sort_disc"], _["sort_tx"], _["sort_vol"]])

f8, f9, f10, f11, f12 = st.columns([1.3, 1.3, 1.3, 1.4, 1.4])
sel_type = f8.radio(_["f_type"], [_["all"], _["buy"], _["sell"]], horizontal=True, label_visibility="collapsed")
only_with_tkr = f9.checkbox(_["f_only_tkr"], value=True)
only_my_wl = f10.checkbox(_["f_only_wl"], value=False)
hide_bulk_dumps = f11.checkbox(_["f_hide_bulk"], value=True)

deep_ticker_df = pd.DataFrame()
with f12:
    if target_ticker:
        if st.button(f"{_['f_deep_btn']}: {target_ticker}", use_container_width=True):
            with st.spinner(_["loading"]):
                deep_ticker_df, deep_src = fetch_congress_trades(bargo_key=bargo_api_key, ticker_query=target_ticker)
                if not deep_ticker_df.empty and deep_src:
                    source_name = deep_src
    else:
        st.markdown(
            f"<div style='padding-top:6px; text-align:right; color:#71717A; font-family:JetBrains Mono,monospace; font-size:0.76rem;'>"
            f"{_['src_lbl']} <b>{source_name}</b></div>",
            unsafe_allow_html=True
        )

df_work = deep_ticker_df.copy() if not deep_ticker_df.empty else df_base.copy()

if target_ticker and deep_ticker_df.empty:
    df_work = df_work[df_work["Ticker"] == target_ticker]
if only_with_tkr:
    df_work = df_work[df_work["Ticker"] != ""]
if only_my_wl:
    df_work = df_work[df_work["Ticker"].isin(my_tickers)]
if sel_pol != _["f_pol_all"]:
    df_work = df_work[df_work["Politician"] == sel_pol]
if sel_chamber != _["all"]:
    df_work = df_work[df_work["Chamber"] == sel_chamber]
if sel_party != _["all"]:
    df_work = df_work[df_work["Party"] == sel_party]
if sel_type == _["buy"]:
    df_work = df_work[df_work["TypeKey"] == "BUY"]
elif sel_type == _["sell"]:
    df_work = df_work[df_work["TypeKey"] == "SELL"]
if max_lag_opt != "ALL":
    lag_limit = int(max_lag_opt.replace("d", ""))
    df_work = df_work[df_work["LagDays"].notna() & (df_work["LagDays"] <= lag_limit)]

bulk_dropped = 0
if hide_bulk_dumps and not df_work.empty:
    grp_counts = df_work.groupby(["Politician", "DiscDate"])["Asset"].transform("count")
    bulk_mask = grp_counts > 50
    bulk_dropped = int(bulk_mask.sum())
    if bulk_dropped > 0 and bulk_dropped < len(df_work):
        df_work = df_work[~bulk_mask]

if bulk_dropped > 0:
    st.warning(_["bulk_warn"].format(cnt=bulk_dropped))

if df_work.empty:
    st.info(_["no_matches"])
    if target_ticker:
        st.caption(_["no_matches_tip"].format(btn=_["f_deep_btn"], tkr=target_ticker))
    st.stop()

# Řazení podle volby uživatele
if sel_sort == _["sort_tx"]:
    df_work = df_work.sort_values(["TxDate", "DiscDate"], ascending=False).reset_index(drop=True)
elif sel_sort == _["sort_vol"]:
    df_work = df_work.sort_values(["EstUSD", "DiscDate"], ascending=False).reset_index(drop=True)
else:
    df_work = df_work.sort_values(["DiscDate", "TxDate"], ascending=False).reset_index(drop=True)

# --- KPI METRICS & REGIME BAR ---
buys_df = df_work[df_work["TypeKey"] == "BUY"]
sells_df = df_work[df_work["TypeKey"] == "SELL"]
est_buys = float(buys_df["EstUSD"].sum())
est_sells = float(sells_df["EstUSD"].sum())
net_flow = est_buys - est_sells
cnt_buy, cnt_sell = len(buys_df), len(sells_df)
uniq_pols = int(df_work["Politician"].nunique())
valid_lags = df_work["LagDays"].dropna()
avg_lag = float(valid_lags.mean()) if not valid_lags.empty else None
avg_lag_str = f"{avg_lag:.1f} d" if avg_lag is not None else "N/A"

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric(_["m_buys"], f"${est_buys:,.0f}", f"{cnt_buy}x", delta_color="off")
k2.metric(_["m_sells"], f"${est_sells:,.0f}", f"{cnt_sell}x", delta_color="off")
k3.metric(_["m_net"], f"${net_flow:+,.0f}")
k4.metric(_["m_cnt"], f"{len(df_work):,}", f"{uniq_pols} {_['m_pol_unit']}", delta_color="off")
k5.metric(_["m_lag"], avg_lag_str)

if net_flow > 0:
    b_bg, b_bd, b_txt = "rgba(34,197,94,0.10)", "#22C55E", _["reg_bull"]
elif net_flow < 0:
    b_bg, b_bd, b_txt = "rgba(239,68,68,0.10)", "#EF4444", _["reg_bear"]
else:
    b_bg, b_bd, b_txt = "rgba(161,161,170,0.10)", "#71717A", _["reg_neut"]

scope_lbl = target_ticker if target_ticker else (sel_pol if sel_pol != _["f_pol_all"] else _["default_scope"])
st.markdown(
    f'<div class="cong-regime-bar" style="background:{b_bg}; border:1px solid {b_bd}; color:#F4F4F5;">'
    f'<span><b>{scope_lbl} · {_["net_flow_lbl"]}:</b> <span style="color:{b_bd}; font-weight:700;">${net_flow:+,.0f}</span></span>'
    f'<span style="color:#D4D4D8;">{b_txt}</span>'
    f'</div>',
    unsafe_allow_html=True
)

tab_over, tab_stats, tab_ai = st.tabs([_["tab_over"], _["tab_stats"], _["tab_ai"]])

# --- TAB 1: OVERVIEW & TRADES ---
with tab_over:
    ch1, ch2 = st.columns(2)

    with ch1:
        st.markdown(f'<div class="cong-sec-label">{_["chart_top"]}</div>', unsafe_allow_html=True)
        df_t = df_work[df_work["Ticker"] != ""].copy()
        if not df_t.empty:
            top_t = df_t.groupby("Ticker")["EstUSD"].sum().sort_values(ascending=False).head(10).index.tolist()
            sub_t = df_t[df_t["Ticker"].isin(top_t)]
            buy_by_t = sub_t[sub_t["TypeKey"] == "BUY"].groupby("Ticker")["EstUSD"].sum().reindex(top_t, fill_value=0.0)
            sell_by_t = sub_t[sub_t["TypeKey"] == "SELL"].groupby("Ticker")["EstUSD"].sum().reindex(top_t, fill_value=0.0)

            fig_t = go.Figure()
            fig_t.add_trace(go.Bar(y=top_t[::-1], x=buy_by_t.values[::-1], name=_["buy"], orientation="h", marker_color="#22C55E"))
            fig_t.add_trace(go.Bar(y=top_t[::-1], x=(-sell_by_t.values[::-1]), name=_["sell"], orientation="h", marker_color="#EF4444"))
            fig_t.add_vline(x=0, line_width=1, line_color="#71717A")
            fig_t.update_layout(
                template="plotly_dark", paper_bgcolor="#0D0F12", plot_bgcolor="#0D0F12",
                barmode="relative", height=340, margin=dict(l=0, r=10, t=10, b=0),
                hovermode="y unified", xaxis=dict(showgrid=True, gridcolor="#1F2227", tickprefix="$"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_t, use_container_width=True, config={"displayModeBar": False})

    with ch2:
        st.markdown(f'<div class="cong-sec-label">{_["chart_party"]}</div>', unsafe_allow_html=True)
        df_p = df_work.copy()
        df_p["Group"] = df_p["Party"] + " (" + df_p["Chamber"] + ")"
        grp_b = df_p[df_p["TypeKey"] == "BUY"].groupby("Group")["EstUSD"].sum()
        grp_s = df_p[df_p["TypeKey"] == "SELL"].groupby("Group")["EstUSD"].sum()
        all_grps = sorted(set(grp_b.index.tolist() + grp_s.index.tolist()))

        if all_grps:
            fig_p = go.Figure()
            fig_p.add_trace(go.Bar(x=all_grps, y=[grp_b.get(g, 0.0) for g in all_grps], name=_["buy"], marker_color="#22C55E"))
            fig_p.add_trace(go.Bar(x=all_grps, y=[grp_s.get(g, 0.0) for g in all_grps], name=_["sell"], marker_color="#EF4444"))
            fig_p.update_layout(
                template="plotly_dark", paper_bgcolor="#0D0F12", plot_bgcolor="#0D0F12",
                barmode="group", height=340, margin=dict(l=0, r=10, t=10, b=0),
                hovermode="x unified", yaxis=dict(showgrid=True, gridcolor="#1F2227", tickprefix="$"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_p, use_container_width=True, config={"displayModeBar": False})

    st.markdown(f'<div class="cong-sec-label">{_["tbl_h"]} · {len(df_work)}</div>', unsafe_allow_html=True)
    type_disp = {"BUY": _["buy"], "SELL": _["sell"], "OTHER": _["other"]}
    df_tbl = df_work.copy()
    df_tbl["Trade"] = df_tbl["TypeKey"].map(type_disp)
    df_tbl["Lag"] = df_tbl["LagDays"].apply(lambda x: f"+{int(x)}d" if pd.notna(x) else "-")

    show_cols = ["DiscDate", "TxDate", "Lag", "Ticker", "Asset", "Trade", "AmountRange", "Politician", "Party", "Chamber", "State"]
    if df_tbl["PerfPct"].notna().any():
        df_tbl["Perf"] = df_tbl["PerfPct"].apply(lambda x: f"{x:+.1f}%" if pd.notna(x) else "-")
        show_cols.append("Perf")

    df_disp = df_tbl[show_cols].copy()
    if current_lang == "CZ":
        col_ren = {
            "DiscDate": "Nahlášeno", "TxDate": "Obchod", "Lag": "Prodleva",
            "Asset": "Aktivum", "Trade": "Typ", "AmountRange": "Pásmo ($)",
            "Politician": "Politik", "Party": "Strana", "Chamber": "Komora", "State": "Stát", "Perf": "Výkonnost"
        }
    else:
        col_ren = {
            "DiscDate": "Disclosed", "TxDate": "Trade Date", "Lag": "Lag",
            "Asset": "Asset", "Trade": "Type", "AmountRange": "Amount ($)",
            "Politician": "Politician", "Party": "Party", "Chamber": "Chamber", "State": "State", "Perf": "Return"
        }
    df_disp = df_disp.rename(columns=col_ren)
    trade_col_name = col_ren["Trade"]

    def style_trade_col(val):
        if val in (_["buy"], "BUY", "NÁKUP"):
            return "color: #22C55E; font-weight: 700;"
        if val in (_["sell"], "SELL", "PRODEJ"):
            return "color: #EF4444; font-weight: 700;"
        return "color: #A1A1AA;"

    col_cfg = {
        col_ren["DiscDate"]: st.column_config.TextColumn(width="small"),
        col_ren["TxDate"]: st.column_config.TextColumn(width="small"),
        col_ren["Lag"]: st.column_config.TextColumn(width="small"),
        "Ticker": st.column_config.TextColumn(width="small"),
        col_ren["Asset"]: st.column_config.TextColumn(width="medium"),
        col_ren["Trade"]: st.column_config.TextColumn(width="small"),
        col_ren["AmountRange"]: st.column_config.TextColumn(width="medium"),
        col_ren["Politician"]: st.column_config.TextColumn(width="medium"),
        col_ren["Party"]: st.column_config.TextColumn(width="small"),
        col_ren["Chamber"]: st.column_config.TextColumn(width="small"),
        col_ren["State"]: st.column_config.TextColumn(width="small"),
    }

    st.dataframe(
        df_disp.style.map(style_trade_col, subset=[trade_col_name]),
        use_container_width=True,
        hide_index=True,
        height=520,
        column_config=col_cfg
    )

# --- TAB 2: PORTFOLIO OVERLAP & TOP POLITICIANS ---
with tab_stats:
    st.markdown(f'<div class="cong-sec-label">{_["wl_overlap_h"]}</div>', unsafe_allow_html=True)
    df_ov = df_work[df_work["Ticker"].isin(my_tickers)].copy()
    if df_ov.empty:
        st.info(_["wl_overlap_empty"])
    else:
        ov_summary = []
        net_col_ov = "Čistý tok ($)" if current_lang == "CZ" else "Net Flow ($)"
        for tk in sorted(df_ov["Ticker"].unique()):
            sub_tk = df_ov[df_ov["Ticker"] == tk]
            b_cnt = int((sub_tk["TypeKey"] == "BUY").sum())
            s_cnt = int((sub_tk["TypeKey"] == "SELL").sum())
            b_vol = float(sub_tk[sub_tk["TypeKey"] == "BUY"]["EstUSD"].sum())
            s_vol = float(sub_tk[sub_tk["TypeKey"] == "SELL"]["EstUSD"].sum())
            pols = ", ".join(sub_tk["Politician"].unique()[:4])
            src_tag = "Portfolio" if tk in portfolio_tickers else "Watchlist"
            ov_summary.append({
                "Ticker": tk,
                "Seznam" if current_lang == "CZ" else "List": src_tag,
                "Nákupy" if current_lang == "CZ" else "Buys": b_cnt,
                "Prodeje" if current_lang == "CZ" else "Sells": s_cnt,
                net_col_ov: b_vol - s_vol,
                "Politici" if current_lang == "CZ" else "Politicians": pols
            })
        df_ov_tbl = pd.DataFrame(ov_summary).sort_values(net_col_ov, ascending=False)
        st.dataframe(
            df_ov_tbl.style.format({net_col_ov: "${:+,.0f}"}),
            use_container_width=True,
            hide_index=True
        )

    st.markdown("---")
    st.markdown(f'<div class="cong-sec-label">{_["top_pol_h"]} · {uniq_pols}</div>', unsafe_allow_html=True)
    pol_rows = []
    net_col_pol = "Čistý tok ($)" if current_lang == "CZ" else "Net Flow ($)"
    for pol_name, grp in df_work.groupby("Politician"):
        b_c = int((grp["TypeKey"] == "BUY").sum())
        s_c = int((grp["TypeKey"] == "SELL").sum())
        vol_tot = float(grp["EstUSD"].sum())
        net_v = float(grp[grp["TypeKey"] == "BUY"]["EstUSD"].sum() - grp[grp["TypeKey"] == "SELL"]["EstUSD"].sum())
        avg_l = grp["LagDays"].dropna().mean()
        pol_rows.append({
            "Politik" if current_lang == "CZ" else "Politician": pol_name,
            "Strana" if current_lang == "CZ" else "Party": grp["Party"].iloc[0],
            "Komora" if current_lang == "CZ" else "Chamber": grp["Chamber"].iloc[0],
            "Obchody" if current_lang == "CZ" else "Trades": len(grp),
            "Nákupy / Prodeje" if current_lang == "CZ" else "Buys / Sells": f"{b_c} / {s_c}",
            "Odhad objemu ($)" if current_lang == "CZ" else "Est. Volume ($)": vol_tot,
            net_col_pol: net_v,
            "Prům. prodleva (d)" if current_lang == "CZ" else "Avg Lag (d)": round(float(avg_l), 1) if pd.notna(avg_l) else None
        })
    if pol_rows:
        vol_col = "Odhad objemu ($)" if current_lang == "CZ" else "Est. Volume ($)"
        df_pol_tbl = pd.DataFrame(pol_rows).sort_values(vol_col, ascending=False)
        st.dataframe(
            df_pol_tbl.style.format({vol_col: "${:,.0f}", net_col_pol: "${:+,.0f}"}),
            use_container_width=True,
            hide_index=True,
            height=520
        )

# --- TAB 3: AI ANALÝZA KONGRESU + GITHUB ARCHIV ---
with tab_ai:
    if not api_key or not selected_model:
        st.warning(_["ai_no_key"])
    else:
        top_buy_tickers = df_work[(df_work["TypeKey"] == "BUY") & (df_work["Ticker"] != "")].groupby("Ticker")["EstUSD"].sum().sort_values(ascending=False).head(8).to_dict()
        top_sell_tickers = df_work[(df_work["TypeKey"] == "SELL") & (df_work["Ticker"] != "")].groupby("Ticker")["EstUSD"].sum().sort_values(ascending=False).head(8).to_dict()
        sample_trades = df_work[["DiscDate", "TxDate", "LagDays", "Ticker", "Asset", "TypeKey", "AmountRange", "Politician", "Party", "Chamber"]].head(35).to_dict("records")

        cong_context = {
            "scope": scope_lbl,
            "total_trades": len(df_work),
            "unique_politicians": uniq_pols,
            "buy_count": cnt_buy,
            "sell_count": cnt_sell,
            "est_buys_usd": round(est_buys, 0),
            "est_sells_usd": round(est_sells, 0),
            "net_flow_usd": round(net_flow, 0),
            "avg_reporting_lag_days": round(avg_lag, 1) if avg_lag is not None else None,
            "my_portfolio_tickers": portfolio_tickers,
            "top_bought_tickers_usd": top_buy_tickers,
            "top_sold_tickers_usd": top_sell_tickers,
            "recent_trades_sample": sample_trades
        }
        cong_json_str = json.dumps(cong_context, ensure_ascii=False, default=str)

        if st.button(_["ai_gen_btn"], type="primary", use_container_width=True):
            now_dt = datetime.now(ZoneInfo("Europe/Prague"))
            datum_str = now_dt.strftime("%d. %m. %Y %H:%M")
            lang_instr = "výhradně spisovnou, přirozenou češtinou bez omáček" if current_lang == "CZ" else "in clean, concise institutional English"
            prompt_cong = f"""Jsi seniorní analytik alternativních dat specializující se na hlášení STOCK Act (obchody amerického Kongresu).
Vypracuj hutný a věcný rozbor vyfiltrovaných kongresových obchodů ({scope_lbl}) {lang_instr} (rozsah 350–450 slov, začni rovnou bodem 1).

PŘÍSNÁ PRAVIDLA:
- Používej výhradně čísla, tickery a jména z přiloženého JSONu. Nic si nevymýšlej.
- Upozorni na prodlevu mezi obchodem a nahlášením (STOCK Act lag), pokud je vysoká.

STRUKTURA VÝSTUPU:
1. **CELKOVÝ TOK KAPITÁLU & SHODA STRAN**
  - Zhodnoť čistý tok (${net_flow:+,.0f}), poměr nákupů vs. prodejů a zda se na klíčových tickerech shodují demokraté i republikáni.
2. **SEKTOROVÁ KONCENTRACE & NEJVÝZNAMNĚJŠÍ OBCHODY**
  - Vypíchni nejčastěji nakupované a prodávané tituly, nejaktivnější politiky a případný průnik s mým portfoliem.
3. **KVALITA SIGNÁLU & PRODLEVA HLÁŠENÍ**
  - Vyhodnoť čerstvost dat (průměrná prodleva {avg_lag_str}) a odděl signál od šumu (malé rutinní rebalancování vs. velké sázky).
4. **AKČNÍ ZÁVĚR PRO INVESTORA**
  - 2–3 konkrétní body, které tituly stojí za hlubší fundamentální analýzu.

SUROVÁ DATA STOCK ACT:
{cong_json_str}"""
            with st.spinner(_["ai_spin"]):
                try:
                    memo_txt = call_llm_api([{"role": "user", "content": prompt_cong}], api_key, model_provider, selected_model, temperature=0.2, timeout=35, max_tokens=1600)
                    rep_id = f"{now_dt.strftime('%Y%m%d_%H%M%S')}_CONG_{scope_lbl.replace(' ', '_')}"
                    st.session_state.cong_ai_memo = {
                        "id": rep_id,
                        "datum": datum_str,
                        "scope": scope_lbl,
                        "hlavni_nadpis": f"AI Rozbor Kongresu: {scope_lbl} ({datum_str})",
                        "obsah": memo_txt,
                        "chat": []
                    }
                    st.session_state.cong_ai_saved_id = None
                    st.session_state.cong_ai_chat = []
                except Exception as e:
                    st.error(f"AI Error: {e}")

        if st.session_state.cong_ai_memo:
            mo = st.session_state.cong_ai_memo
            with st.container(border=True):
                st.markdown(
                    f'<div class="cong-memo-meta">{mo["datum"]}  ·  {_["ai_memo_tag"]}  ·  {mo["scope"]}</div>',
                    unsafe_allow_html=True
                )
                st.markdown(mo["obsah"])

            saved_chat_len = len(mo.get("chat", []))
            curr_chat_len = len(st.session_state.cong_ai_chat)
            has_unsaved_chat = (st.session_state.cong_ai_saved_id == mo["id"] and curr_chat_len != saved_chat_len)

            ca1, ca2 = st.columns([4, 1.2])
            with ca1:
                if st.session_state.cong_ai_saved_id == mo["id"] and not has_unsaved_chat:
                    st.info(_["ai_already_saved"])
                else:
                    btn_lbl = f"Aktualizovat Analýzu + Chat ({curr_chat_len} zpráv) na GitHub" if has_unsaved_chat else _["ai_save"]
                    if st.button(btn_lbl, key="save_cong_ai_btn"):
                        arch = load_congress_archive()
                        mo["chat"] = list(st.session_state.cong_ai_chat)
                        idx_ex = next((i for i, x in enumerate(arch) if x.get("id") == mo["id"]), None)
                        if idx_ex is not None:
                            arch[idx_ex] = mo
                        else:
                            arch.insert(0, mo)
                        save_congress_archive(arch, commit_msg=f"Congress AI: Uložen rozbor {mo['scope']}")
                        st.session_state.cong_ai_memo = mo
                        st.session_state.cong_ai_saved_id = mo["id"]
                        st.success(_["ai_saved_ok"])
            with ca2:
                if st.button(_["ai_hide"], use_container_width=True, key="hide_cong_ai_btn"):
                    st.session_state.cong_ai_memo = None
                    st.session_state.cong_ai_saved_id = None
                    st.rerun()

        c_ch1, c_ch2 = st.columns([5, 1.2])
        c_ch1.markdown(f'<div class="cong-sec-label">{_["ai_chat_h"]}</div>', unsafe_allow_html=True)
        if st.session_state.cong_ai_chat:
            if c_ch2.button(_["ai_clr_chat"], use_container_width=True, key="clr_cong_chat"):
                st.session_state.cong_ai_chat = []
                st.rerun()

        for msg in st.session_state.cong_ai_chat:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if q_cong := st.chat_input(_["ai_chat_ph"], key="cong_ai_chat_in"):
            st.session_state.cong_ai_chat.append({"role": "user", "content": q_cong})
            with st.chat_message("user"):
                st.markdown(q_cong)
            with st.chat_message("assistant"):
                with st.spinner(_["ai_spin"]):
                    lang_rep = "Odpovídej čistou češtinou, věcně a s přesnými čísly." if current_lang == "CZ" else "Answer in clean, concise English with exact numbers."
                    msgs = [{"role": "system", "content": f"Jsi Senior Alternative Data Analyst pro US Congress STOCK Act. Data: {cong_json_str}. {lang_rep}"}]
                    for m in st.session_state.cong_ai_chat[-6:-1]:
                        msgs.append({"role": m["role"], "content": m["content"]})
                    msgs.append({"role": "user", "content": q_cong})
                    try:
                        ans = call_llm_api(msgs, api_key, model_provider, selected_model, temperature=0.2, timeout=30, max_tokens=1000)
                    except Exception as e:
                        ans = f"AI Error ({e})."
                    st.markdown(ans)
            if not ans.startswith("AI Error"):
                st.session_state.cong_ai_chat.append({"role": "assistant", "content": ans})
                st.rerun()

        all_cong_arch = load_congress_archive()
        if all_cong_arch:
            st.markdown("---")
            st.markdown(f'<div class="cong-sec-label">{_["ai_saved_list"]} · {len(all_cong_arch)}</div>', unsafe_allow_html=True)
            for sm in all_cong_arch:
                chat_cnt = len(sm.get("chat", []))
                chat_tag = f" · {chat_cnt} zpráv" if chat_cnt > 0 else ""
                sc1, sc2, sc3 = st.columns([5, 1, 1])
                sc1.markdown(f"`{sm.get('datum', '')}` · **{sm.get('hlavni_nadpis', '')}**{chat_tag}")
                if sc2.button(_["ai_load"], key=f"load_cong_{sm.get('id')}", use_container_width=True):
                    st.session_state.cong_ai_memo = sm
                    st.session_state.cong_ai_saved_id = sm.get("id")
                    st.session_state.cong_ai_chat = list(sm.get("chat", []))
                    st.rerun()
                if sc3.button(_["ai_del"], key=f"del_cong_{sm.get('id')}", use_container_width=True):
                    new_arch = [r for r in all_cong_arch if r.get("id") != sm.get("id")]
                    save_congress_archive(new_arch, commit_msg="Congress AI: Smazán rozbor")
                    if st.session_state.cong_ai_memo and st.session_state.cong_ai_memo.get("id") == sm.get("id"):
                        st.session_state.cong_ai_memo = None
                        st.session_state.cong_ai_chat = []
                    st.rerun()