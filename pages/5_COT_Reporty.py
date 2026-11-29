import streamlit as st
import pandas as pd
import requests
import zipfile
import io
import json
import os
import sys
import random
import datetime
import base64
import subprocess
import urllib.request
import urllib.error
from zoneinfo import ZoneInfo
import plotly.graph_objects as go

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | COT", layout="wide", initial_sidebar_state="collapsed")

# --- DIRECTORY MANAGEMENT ---
aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
COT_ARCHIVE_FILE = os.path.join(hlavni_slozka, "cot_ai_archive.json")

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
.cot-sec-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 18px 0 10px 0;
}
.cot-regime-bar {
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
.cot-memo-meta {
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
        "title": "COT REPORTY (COMMITMENTS OF TRADERS)",
        "desc": "ANALÝZA POZIC 'SMART MONEY' (COMMERCIALS) VS. SPEKULANTŮ (NON-COMMERCIALS), COT INDEX A AI ROZBOR.",
        "spin_data": "STAHOVÁNÍ HISTORICKÝCH DAT Z CFTC...", 
        "err_data": "SYS ERR: SPOJENÍ S CFTC BLOKOVÁNO.", 
        "search_lbl": "VLASTNÍ VYHLEDÁVÁNÍ TRHU",
        "search_ph": "Vyhledat...",
        "sel_univ": "VÝBĚR Z DATABÁZE CFTC",
        "btn_add": "ULOŽIT DO WATCHLISTU", 
        "succ_add": "SYSTÉM AKTUALIZOVÁN.",
        "h_watch": "MŮJ COT WATCHLIST", 
        "sel_watch": "ULOŽENÉ TRHY",
        "btn_rem": "ODEBRAT Z WATCHLISTU", 
        "succ_rem": "ODSTRANĚNO.",
        "db_empty": "DATABÁZE JE PRÁZDNÁ.",
        "tab_chart": "GRAF NET POZIC",
        "tab_ai": "AI COT ROZBOR",
        "tab_raw": "SUROVÁ DATA (CFTC)",
        "m_comm": "Net Commercials",
        "m_nonc": "Net Non-Commercials",
        "m_comm_idx": "Commercials COT Index",
        "m_nonc_idx": "Spekulanti COT Index",
        "reg_bull": "BÝČÍ EXTRÉM SMART MONEY (Commercials COT Index > 80 %)",
        "reg_bear": "MEDVĚDÍ EXTRÉM SMART MONEY (Commercials COT Index < 20 %)",
        "reg_neut": "NEUTRÁLNÍ ZÓNA (Bez extrémní divergence)",
        "help_title": "NÁPOVĚDA & VYSVĚTLIVKY (JAK ČÍST COT)",
        "help_text": """
* **Commercials (Zelená / Smart Money):** Velké instituce, banky a producenti. Sledujeme u nich **obraty a extrémy**.
* **Non-Commercials (Červená / Spekulanti):** Hedge fondy a trend-followeři.
* **COT Index (0–100 %):** Ukazuje, kde se aktuální Net pozice nachází vůči 2letému rozmezí. Hodnota **> 80 %** u Commercials značí silné býčí natažení gumy (Smart Money agresivně nakupují proti spekulantům), **< 20 %** značí medvědí extrém.
        """,
        "leg_comm": "Commercials (Zajišťovatelé)",
        "leg_nonc": "Non-Commercials (Spekulanti)",
        "err_hist": "Pro tento trh není dostatek historických dat.",
        "raw_title": "KOMPLETNÍ ZÁZNAM CFTC:",
        "raw_desc": "Pohled do všech dostupných sloupců a kategorií pro vybraný trh.",
        "ai_no_key": "Pro AI analýzu nastavte GROQ_API_KEY v Secrets a vyberte model v Nastavení.",
        "ai_gen_btn": "Vygenerovat AI rozbor COT pozic",
        "ai_spin": "AI vyhodnocuje pozice Commercials vs. Non-Commercials, týdenní změny a COT Index...",
        "ai_save": "Uložit do cot_ai_archive.json (GitHub)",
        "ai_saved_ok": "COT rozbor uložen do archivu a synchronizován na GitHub.",
        "ai_already_saved": "Tento COT rozbor je již uložený.",
        "ai_hide": "Skrýt rozbor",
        "ai_saved_list": "ULOŽENÉ COT AI ROZBORY",
        "ai_load": "Načíst",
        "ai_del": "Smazat",
        "ai_chat_h": "KONZULTACE S AI NAD TÍMTO COT REPORTEM",
        "ai_chat_ph": "Zeptejte se na extrémy Commercials, trend spekulantů nebo týdenní posun...",
        "ai_clr_chat": "Nový chat"
    },
    "EN": {
        "title": "COT REPORTS (COMMITMENTS OF TRADERS)",
        "desc": "POSITION TRACKING: 'SMART MONEY' (COMMERCIALS) VS. SPECULATORS (NON-COMMERCIALS), COT INDEX & AI BRIEF.",
        "spin_data": "DOWNLOADING CFTC HISTORY...", 
        "err_data": "SYS ERR: CFTC CONNECTION BLOCKED.", 
        "search_lbl": "CUSTOM MARKET SEARCH",
        "search_ph": "Search...",
        "sel_univ": "SELECT FROM CFTC DATABASE",
        "btn_add": "COMMIT TO WATCHLIST", 
        "succ_add": "SYSTEM UPDATED.",
        "h_watch": "MY COT WATCHLIST", 
        "sel_watch": "SAVED MARKETS",
        "btn_rem": "REMOVE FROM WATCHLIST", 
        "succ_rem": "REMOVED.",
        "db_empty": "DATABASE IS EMPTY.",
        "tab_chart": "NET POSITIONS CHART",
        "tab_ai": "AI COT ANALYSIS",
        "tab_raw": "RAW CFTC DATA",
        "m_comm": "Net Commercials",
        "m_nonc": "Net Non-Commercials",
        "m_comm_idx": "Commercials COT Index",
        "m_nonc_idx": "Speculators COT Index",
        "reg_bull": "BULLISH SMART MONEY EXTREME (Commercials COT Index > 80%)",
        "reg_bear": "BEARISH SMART MONEY EXTREME (Commercials COT Index < 20%)",
        "reg_neut": "NEUTRAL ZONE (No extreme divergence)",
        "help_title": "GUIDE & GLOSSARY (HOW TO READ COT)",
        "help_text": """
* **Commercials (Green / Smart Money):** Large institutions, banks, and producers. Focus on **extremes and reversals**.
* **Non-Commercials (Red / Speculators):** Hedge funds and trend-followers.
* **COT Index (0–100%):** Shows where current Net positioning sits within its 2-year range. **> 80%** for Commercials signals a bullish rubber-band extreme; **< 20%** signals a bearish extreme.
        """,
        "leg_comm": "Commercials (Hedgers)",
        "leg_nonc": "Non-Commercials (Speculators)",
        "err_hist": "Not enough historical data for this market.",
        "raw_title": "COMPLETE CFTC RECORD:",
        "raw_desc": "View all available columns and categories for the selected market.",
        "ai_no_key": "Configure GROQ_API_KEY in Secrets and select a model in Settings.",
        "ai_gen_btn": "Generate AI COT Positioning Analysis",
        "ai_spin": "AI is evaluating Commercials vs. Non-Commercials, weekly shifts & COT Index...",
        "ai_save": "Save to cot_ai_archive.json (GitHub)",
        "ai_saved_ok": "COT analysis saved to archive and synced to GitHub.",
        "ai_already_saved": "This COT analysis is already saved.",
        "ai_hide": "Hide analysis",
        "ai_saved_list": "SAVED COT AI ANALYSES",
        "ai_load": "Load",
        "ai_del": "Delete",
        "ai_chat_h": "AI CONSULTATION ON THIS COT REPORT",
        "ai_chat_ph": "Ask about Commercials extremes, speculator trend, or weekly shift...",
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

def load_cot_archive():
    if os.path.exists(COT_ARCHIVE_FILE):
        try:
            with open(COT_ARCHIVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    return d
        except Exception:
            pass
    return []

def save_cot_archive(arch_list, commit_msg="COT AI: Aktualizace archivu"):
    with open(COT_ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(arch_list, f, indent=4, ensure_ascii=False)
    git_sync_file(COT_ARCHIVE_FILE, commit_msg)

def save_data(data):
    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    try:
        if "GITHUB_TOKEN" in st.secrets:
            token, owner, repo = st.secrets["GITHUB_TOKEN"], st.secrets["GITHUB_OWNER"], st.secrets["GITHUB_REPO"]
            url = f"https://api.github.com/repos/{owner}/{repo}/contents/watchlist.json"
            headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            sha = requests.get(url, headers=headers).json().get("sha")
            payload = {"message": "SYS: COT Watchlist Sync", "content": base64.b64encode(json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")).decode("utf-8"), "branch": "main"}
            if sha:
                payload["sha"] = sha
            requests.put(url, headers=headers, json=payload)
    except Exception:
        pass

@st.cache_data(ttl=3600*12)
def load_cot_data():
    year = datetime.datetime.now().year
    headers = {"User-Agent": "Lubor Pokorny (pokornyl98@gmail.com)"}
    def fetch_year(y):
        try:
            res = requests.get(f"https://www.cftc.gov/files/dea/history/deacot{y}.zip", headers=headers, timeout=15)
            if res.status_code == 200:
                with zipfile.ZipFile(io.BytesIO(res.content)) as z:
                    return pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), low_memory=False)
        except Exception:
            pass
        return pd.DataFrame()
    return pd.concat([fetch_year(year), fetch_year(year - 1)], ignore_index=True)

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

with st.spinner(_["spin_data"]):
    cot_df = load_cot_data()
if cot_df is None or cot_df.empty:
    st.error(_["err_data"])
    st.stop()

try:
    with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    if "cot_watchlist" not in data:
        data["cot_watchlist"] = []
except Exception:
    data = {"cot_watchlist": [], "settings": {}}

saved_settings = data.get("settings", {})
api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

for k, v in [("cot_ai_ctx", None), ("cot_ai_memo", None), ("cot_ai_saved_id", None), ("cot_ai_chat", [])]:
    if k not in st.session_state:
        st.session_state[k] = v

c1, c2 = st.columns([1, 1])
vybrany_trh = None
markets = sorted(cot_df['Market and Exchange Names'].dropna().unique())

with c1:
    st.markdown(f"**{_['search_lbl']}**")
    search_term = st.text_input("Hledat", placeholder=_["search_ph"], label_visibility="collapsed").strip().lower()
    nabidka_trhu = [m for m in markets if search_term in m.lower()] if search_term else markets
    univ_trh = st.selectbox(_["sel_univ"], [""] + nabidka_trhu)
    
    if univ_trh:
        vybrany_trh = univ_trh
        if univ_trh not in data["cot_watchlist"]:
            if st.button(_["btn_add"], use_container_width=True):
                data["cot_watchlist"].append(univ_trh)
                save_data(data)
                st.success(_["succ_add"])
                st.rerun()

with c2:
    st.markdown(f"**{_['h_watch']}**")
    if not data["cot_watchlist"]:
        st.caption(_["db_empty"])
    else:
        watch_trh = st.selectbox(_["sel_watch"], [""] + sorted(data["cot_watchlist"]))
        if watch_trh:
            vybrany_trh = watch_trh
            if st.button(_["btn_rem"], use_container_width=True):
                data["cot_watchlist"].remove(watch_trh)
                save_data(data)
                st.success(_["succ_rem"])
                st.rerun()

if vybrany_trh:
    st.markdown("---")
    if st.session_state.cot_ai_ctx != vybrany_trh:
        st.session_state.cot_ai_ctx = vybrany_trh
        st.session_state.cot_ai_memo = None
        st.session_state.cot_ai_saved_id = None
        st.session_state.cot_ai_chat = []

    df_market = cot_df[cot_df['Market and Exchange Names'] == vybrany_trh].copy()
    can_plot = True

    try:
        date_series = None
        for col_name in ['Report_Date_as_YYYY-MM-DD', 'As of Date in Form YYYY-MM-DD', 'Report_Date_as_MM_DD_YYYY', 'As of Date in Form YYMMDD']:
            if col_name in df_market.columns:
                if 'YYMMDD' in col_name:
                    clean = df_market[col_name].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(6)
                    date_series = pd.to_datetime(clean, format='%y%m%d', errors='coerce')
                else:
                    date_series = pd.to_datetime(df_market[col_name], errors='coerce')
                if date_series.notna().any():
                    break

        if date_series is None or not date_series.notna().any():
            possible_cols = [c for c in df_market.columns if 'date' in c.lower() or 'as of' in c.lower()]
            for c in possible_cols:
                parsed = pd.to_datetime(df_market[c], errors='coerce')
                if parsed.notna().any():
                    date_series = parsed
                    break
                clean = df_market[c].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(6)
                parsed = pd.to_datetime(clean, format='%y%m%d', errors='coerce')
                if parsed.notna().any():
                    date_series = parsed
                    break

        if date_series is not None and date_series.notna().any():
            df_market['Date'] = date_series
            df_market = df_market.dropna(subset=['Date']).sort_values('Date')
        else:
            st.error("CHYBA: Časová osa (Datum) v datech CFTC chybí nebo je v neznámém formátu.")
            can_plot = False

        def get_col(possible_lists, exc=[]):
            for inc in possible_lists:
                col = next((c for c in df_market.columns if all(k in c.lower() for k in inc) and not any(k in c.lower() for k in exc)), None)
                if col:
                    return col
            return None

        c_long = get_col([['commercial', 'long', 'all'], ['comm', 'long', 'all'], ['commercial', 'long'], ['comm', 'long']], ['non'])
        c_short = get_col([['commercial', 'short', 'all'], ['comm', 'short', 'all'], ['commercial', 'short'], ['comm', 'short']], ['non'])
        nc_long = get_col([['non', 'commercial', 'long', 'all'], ['noncomm', 'long', 'all'], ['non', 'commercial', 'long'], ['noncomm', 'long']])
        nc_short = get_col([['non', 'commercial', 'short', 'all'], ['noncomm', 'short', 'all'], ['non', 'commercial', 'short'], ['noncomm', 'short']])

        if can_plot and not all([c_long, c_short, nc_long, nc_short]):
            st.error("CHYBA: Názvy sloupců (Commercial / Non-Commercial) nebyly nalezeny.")
            can_plot = False

        comm_idx, nonc_idx = 50.0, 50.0
        if can_plot and len(df_market) > 1:
            df_market['Net Commercials'] = pd.to_numeric(df_market[c_long], errors='coerce') - pd.to_numeric(df_market[c_short], errors='coerce')
            df_market['Net Non-Commercials'] = pd.to_numeric(df_market[nc_long], errors='coerce') - pd.to_numeric(df_market[nc_short], errors='coerce')

            last_c = float(df_market['Net Commercials'].iloc[-1])
            prev_c = float(df_market['Net Commercials'].iloc[-2])
            last_nc = float(df_market['Net Non-Commercials'].iloc[-1])
            prev_nc = float(df_market['Net Non-Commercials'].iloc[-2])

            c_min, c_max = float(df_market['Net Commercials'].min()), float(df_market['Net Commercials'].max())
            nc_min, nc_max = float(df_market['Net Non-Commercials'].min()), float(df_market['Net Non-Commercials'].max())
            comm_idx = ((last_c - c_min) / (c_max - c_min) * 100.0) if (c_max != c_min) else 50.0
            nonc_idx = ((last_nc - nc_min) / (nc_max - nc_min) * 100.0) if (nc_max != nc_min) else 50.0

            km1, km2, km3, km4 = st.columns(4)
            km1.metric(_["m_comm"], f"{last_c:+,.0f}", f"{last_c - prev_c:+,.0f} WoW")
            km2.metric(_["m_nonc"], f"{last_nc:+,.0f}", f"{last_nc - prev_nc:+,.0f} WoW")
            km3.metric(_["m_comm_idx"], f"{comm_idx:.1f} %")
            km4.metric(_["m_nonc_idx"], f"{nonc_idx:.1f} %")

            if comm_idx >= 80:
                b_bg, b_bd, b_txt = "rgba(34,197,94,0.10)", "#22C55E", _["reg_bull"]
            elif comm_idx <= 20:
                b_bg, b_bd, b_txt = "rgba(239,68,68,0.10)", "#EF4444", _["reg_bear"]
            else:
                b_bg, b_bd, b_txt = "rgba(161,161,170,0.10)", "#71717A", _["reg_neut"]

            last_dt_str = df_market['Date'].iloc[-1].strftime("%d. %m. %Y")
            st.markdown(
                f'<div class="cot-regime-bar" style="background:{b_bg}; border:1px solid {b_bd}; color:#F4F4F5;">'
                f'<span><b>{vybrany_trh}</b> ({last_dt_str})</span>'
                f'<span style="color:{b_bd}; font-weight:700;">{b_txt}</span>'
                f'</div>',
                unsafe_allow_html=True
            )

        tab_dash, tab_ai, tab_raw = st.tabs([_["tab_chart"], _["tab_ai"], _["tab_raw"]])

        with tab_dash:
            if can_plot and len(df_market) > 1:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df_market['Date'], y=df_market['Net Commercials'],
                    mode='lines', line=dict(color='#22C55E', width=2),
                    name=_["leg_comm"], fill='tozeroy', fillcolor='rgba(34, 197, 94, 0.08)'
                ))
                fig.add_trace(go.Scatter(
                    x=df_market['Date'], y=df_market['Net Non-Commercials'],
                    mode='lines', line=dict(color='#EF4444', width=2),
                    name=_["leg_nonc"], fill='tozeroy', fillcolor='rgba(239, 68, 68, 0.08)'
                ))
                fig.add_hline(y=0, line_dash="solid", line_color="#71717A", opacity=0.5)
                fig.update_layout(
                    template="plotly_dark", paper_bgcolor="#0D0F12", plot_bgcolor="#0D0F12",
                    margin=dict(l=0, r=0, t=15, b=0), height=500, hovermode='x unified',
                    yaxis=dict(fixedrange=False, showgrid=True, gridcolor='#1F2227', zeroline=False),
                    xaxis=dict(fixedrange=False, showgrid=False)
                )
                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
            elif can_plot:
                st.warning(_["err_hist"])

        with tab_ai:
            if not api_key or not selected_model:
                st.warning(_["ai_no_key"])
            elif can_plot and len(df_market) > 1:
                recent_12 = [
                    {
                        "date": r['Date'].strftime("%Y-%m-%d"),
                        "net_commercials": int(r['Net Commercials']),
                        "net_non_commercials": int(r['Net Non-Commercials'])
                    } for _, r in df_market.tail(12).iterrows()
                ]
                cot_context = {
                    "market": vybrany_trh,
                    "latest_date": df_market['Date'].iloc[-1].strftime("%Y-%m-%d"),
                    "net_commercials": int(last_c),
                    "net_commercials_wow": int(last_c - prev_c),
                    "commercials_cot_index_pct": round(comm_idx, 1),
                    "net_non_commercials": int(last_nc),
                    "net_non_commercials_wow": int(last_nc - prev_nc),
                    "non_commercials_cot_index_pct": round(nonc_idx, 1),
                    "last_12_weeks": recent_12
                }
                cot_json_str = json.dumps(cot_context, ensure_ascii=False)

                if st.button(_["ai_gen_btn"], type="primary", use_container_width=True):
                    now_dt = datetime.datetime.now(ZoneInfo("Europe/Prague"))
                    datum_str = now_dt.strftime("%d. %m. %Y %H:%M")
                    lang_instr = "výhradně spisovnou, přirozenou češtinou bez omáček" if current_lang == "CZ" else "in clean, concise institutional English"
                    prompt_cot = f"""Jsi seniorní futures a komoditní stratég specializující se na CFTC COT reporty.
Vypracuj hutný rozbor COT pozic pro **{vybrany_trh}** {lang_instr} (rozsah 300–400 slov, začni rovnou bodem 1).

PŘÍSNÁ PRAVIDLA:
- Používej výhradně čísla z přiloženého JSONu. Nic si nevymýšlej.

STRUKTURA VÝSTUPU:
1. **EXTRÉMNOST POZIC & COT INDEX**
   - Vyhodnoť Commercials COT Index ({comm_idx:.1f} %) vs. Spekulanty ({nonc_idx:.1f} %) — je guma extrémně natažená, nebo jde o neutrální zónu?
2. **TÝDENNÍ DYNAMIKA (SMART MONEY FLOW)**
   - Popiš vývoj za posledních 12 týdnů a poslední týdenní změnu (WoW) — akumulují Commercials do poklesu, nebo distribuují do růstu?
3. **SWINGOVÝ / POZIČNÍ ZÁVĚR**
   - 2–3 konkrétní body, jaký bias (býčí / medvědí / neutrální) z toho plyne pro střednědobý výhled.

SUROVÁ COT DATA:
{cot_json_str}"""
                    with st.spinner(_["ai_spin"]):
                        try:
                            memo_txt = call_llm_api([{"role": "user", "content": prompt_cot}], api_key, model_provider, selected_model, temperature=0.2, timeout=35, max_tokens=1500)
                            rep_id = f"{now_dt.strftime('%Y%m%d_%H%M%S')}_COT"
                            st.session_state.cot_ai_memo = {
                                "id": rep_id,
                                "datum": datum_str,
                                "market": vybrany_trh,
                                "hlavni_nadpis": f"COT AI Rozbor: {vybrany_trh[:45]} ({datum_str})",
                                "obsah": memo_txt,
                                "chat": []
                            }
                            st.session_state.cot_ai_saved_id = None
                            st.session_state.cot_ai_chat = []
                        except Exception as e:
                            st.error(f"AI Error: {e}")

                if st.session_state.cot_ai_memo:
                    mo = st.session_state.cot_ai_memo
                    with st.container(border=True):
                        st.markdown(
                            f'<div class="cot-memo-meta">{mo["datum"]}  ·  AI COT ROZBOR  ·  {mo["market"]}</div>',
                            unsafe_allow_html=True
                        )
                        st.markdown(mo["obsah"])

                    saved_chat_len = len(mo.get("chat", []))
                    curr_chat_len = len(st.session_state.cot_ai_chat)
                    has_unsaved_chat = (st.session_state.cot_ai_saved_id == mo["id"] and curr_chat_len != saved_chat_len)

                    ca1, ca2 = st.columns([4, 1.2])
                    with ca1:
                        if st.session_state.cot_ai_saved_id == mo["id"] and not has_unsaved_chat:
                            st.info(_["ai_already_saved"])
                        else:
                            btn_lbl = f"Aktualizovat Rozbor + Chat ({curr_chat_len} zpráv) na GitHub" if has_unsaved_chat else _["ai_save"]
                            if st.button(btn_lbl, key="save_cot_ai_btn"):
                                arch = load_cot_archive()
                                mo["chat"] = list(st.session_state.cot_ai_chat)
                                idx_ex = next((i for i, x in enumerate(arch) if x.get("id") == mo["id"]), None)
                                if idx_ex is not None:
                                    arch[idx_ex] = mo
                                else:
                                    arch.insert(0, mo)
                                save_cot_archive(arch, commit_msg=f"COT AI: Uložen rozbor ({mo['datum']})")
                                st.session_state.cot_ai_memo = mo
                                st.session_state.cot_ai_saved_id = mo["id"]
                                st.success(_["ai_saved_ok"])
                    with ca2:
                        if st.button(_["ai_hide"], use_container_width=True, key="hide_cot_ai_btn"):
                            st.session_state.cot_ai_memo = None
                            st.session_state.cot_ai_saved_id = None
                            st.rerun()

                c_ch1, c_ch2 = st.columns([5, 1.2])
                c_ch1.markdown(f'<div class="cot-sec-label">{_["ai_chat_h"]}</div>', unsafe_allow_html=True)
                if st.session_state.cot_ai_chat:
                    if c_ch2.button(_["ai_clr_chat"], use_container_width=True, key="clr_cot_chat"):
                        st.session_state.cot_ai_chat = []
                        st.rerun()

                for msg in st.session_state.cot_ai_chat:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])

                if q_cot := st.chat_input(_["ai_chat_ph"], key="cot_ai_chat_in"):
                    st.session_state.cot_ai_chat.append({"role": "user", "content": q_cot})
                    with st.chat_message("user"):
                        st.markdown(q_cot)
                    with st.chat_message("assistant"):
                        with st.spinner(_["ai_spin"]):
                            lang_rep = "Odpovídej čistou češtinou, věcně a s přesnými čísly." if current_lang == "CZ" else "Answer in clean, concise English with exact numbers."
                            msgs = [{"role": "system", "content": f"Jsi Senior Futures & COT Strategist. Data: {cot_json_str}. {lang_rep}"}]
                            for m in st.session_state.cot_ai_chat[-6:-1]:
                                msgs.append({"role": m["role"], "content": m["content"]})
                            msgs.append({"role": "user", "content": q_cot})
                            try:
                                ans = call_llm_api(msgs, api_key, model_provider, selected_model, temperature=0.2, timeout=30, max_tokens=1000)
                            except Exception as e:
                                ans = f"AI Error ({e})."
                            st.markdown(ans)
                    if not ans.startswith("AI Error"):
                        st.session_state.cot_ai_chat.append({"role": "assistant", "content": ans})
                        st.rerun()

                all_cot_arch = load_cot_archive()
                if all_cot_arch:
                    st.markdown("---")
                    st.markdown(f'<div class="cot-sec-label">{_["ai_saved_list"]} · {len(all_cot_arch)}</div>', unsafe_allow_html=True)
                    for sm in all_cot_arch:
                        chat_cnt = len(sm.get("chat", []))
                        chat_tag = f" · {chat_cnt} zpráv" if chat_cnt > 0 else ""
                        sc1, sc2, sc3 = st.columns([5, 1, 1])
                        sc1.markdown(f"`{sm.get('datum', '')}` · **{sm.get('hlavni_nadpis', '')}**{chat_tag}")
                        if sc2.button(_["ai_load"], key=f"load_cot_{sm.get('id')}", use_container_width=True):
                            st.session_state.cot_ai_memo = sm
                            st.session_state.cot_ai_saved_id = sm.get("id")
                            st.session_state.cot_ai_chat = list(sm.get("chat", []))
                            st.rerun()
                        if sc3.button(_["ai_del"], key=f"del_cot_{sm.get('id')}", use_container_width=True):
                            new_arch = [r for r in all_cot_arch if r.get("id") != sm.get("id")]
                            save_cot_archive(new_arch, commit_msg="COT AI: Smazán rozbor")
                            if st.session_state.cot_ai_memo and st.session_state.cot_ai_memo.get("id") == sm.get("id"):
                                st.session_state.cot_ai_memo = None
                                st.session_state.cot_ai_chat = []
                            st.rerun()

        with tab_raw:
            st.markdown(f'<div class="cot-sec-label">{_["raw_title"]} {vybrany_trh}</div>', unsafe_allow_html=True)
            st.caption(_["raw_desc"])
            clean_df = df_market.drop(columns=['Date', 'Market and Exchange Names'], errors='ignore').copy()
            st.dataframe(clean_df.iloc[::-1], use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"SYS ERR: {e}")