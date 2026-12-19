import streamlit as st
import pandas as pd
import json
import os
import sys
import random
import subprocess
import urllib.request
import urllib.error
from datetime import datetime
from zoneinfo import ZoneInfo
import plotly.graph_objects as go

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | INSIDER", layout="wide", initial_sidebar_state="collapsed")

# --- DIRECTORY MANAGEMENT ---
aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
FILE_PATH = os.path.join(hlavni_slozka, "insider_4f_db.csv")
INS_ARCHIVE_FILE = os.path.join(hlavni_slozka, "insiders_ai_archive.json")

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
.ins-sec-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 18px 0 10px 0;
}
.ins-regime-bar {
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
.ins-memo-meta {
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
        "title": "INSIDER TRANSAKCE (SEC FORM 4)",
        "desc": "SLEDOVÁNÍ NÁKUPŮ A PRODEJŮ MANAGEMENTU (C-SUITE), ČISTÝ TOK KAPITÁLU A AI ROZBOR SIGNÁLŮ.",
        "help_title": "NÁPOVĚDA & VYSVĚTLIVKY (JAK ČÍST FORM 4)",
        "help_text": """
- **Nákupy na volném trhu (Open-Market Buy):** Nejsilnější signál. Manažeři prodávají akcie z mnoha důvodů (daně, diverzifikace, plán 10b5-1), ale nakupují za vlastní peníze jen z jednoho důvodu — věří, že je akcie podhodnocená.
- **Cluster Buying:** Situace, kdy v krátkém čase nakupuje více různých insiderů (např. CEO + CFO + člen představenstva). Historicky silný býčí signál.
- **Prodeje (Sale) & Opce (Option Exercise):** Rutinní prodeje v malém objemu bývají jen odměny. Pozor až na masivní prodeje celých pozic klíčových zakladatelů nebo CEO.
        """,
        "db_select": "DATABÁZE",
        "custom_tick": "VLASTNÍ TICKER",
        "no_db": "SYS ERR: DATABÁZE INSIDER_4F_DB.CSV NENALEZENA.",
        "no_data": "ŽÁDNÁ DATA PRO TENTO TICKER.",
        "buy": "NÁKUP",
        "sell": "PRODEJ",
        "opt": "OPCE",
        "all": "Vše",
        "filter_type": "FILTR TYPU TRANSAKCE",
        "tab_over": "PŘEHLED & TRANSAKCE",
        "tab_ai": "AI ANALÝZA INSIDERŮ",
        "m_buys": "Celkové nákupy ($)",
        "m_sells": "Celkové prodeje ($)",
        "m_net": "Net Insider Flow ($)",
        "m_cnt": "Počet transakcí",
        "m_ratio": "Poměr Nákupy / Prodeje",
        "reg_bull": "AKUMULACE MANAGEMENTEM (Čistý příliv kapitálu insiderů)",
        "reg_bear": "DISTRIBUCE / PRODEJE (Převaha prodejů nad nákupy)",
        "reg_neut": "NEUTRÁLNÍ AKTIVITA",
        "chart_h": "ČASOVÁ OSA INSIDER TRANSAKCÍ (NÁKUPY VS. PRODEJE V USD)",
        "tbl_h": "DETAILNÍ ZÁZNAMY SEC FORM 4",
        "ai_no_key": "Pro AI analýzu nastavte GROQ_API_KEY v Secrets a vyberte model v Nastavení.",
        "ai_gen_btn": "Vygenerovat AI rozbor insider transakcí",
        "ai_spin": "AI vyhodnocuje SEC Form 4 transakce, role insiderů a intenzitu nákupů/prodejů...",
        "ai_save": "Uložit do insiders_ai_archive.json (GitHub)",
        "ai_saved_ok": "Analýza uložena do archivu a synchronizována na GitHub.",
        "ai_already_saved": "Tato analýza je již uložená.",
        "ai_hide": "Skrýt analýzu",
        "ai_saved_list": "ULOŽENÉ INSIDER AI ANALÝZY",
        "ai_load": "Načíst",
        "ai_del": "Smazat",
        "ai_chat_h": "KONZULTACE S AI NAD INSIDER DATY",
        "ai_chat_ph": "Zeptejte se na konkrétního insidera, ceny nákupů nebo sílu signálu...",
        "ai_clr_chat": "Nový chat"
    },
    "EN": {
        "title": "INSIDER TRANSACTIONS (SEC FORM 4)",
        "desc": "TRACKING MANAGEMENT (C-SUITE) BUYS & SELLS, NET INSIDER FLOW & AI SIGNAL ANALYSIS.",
        "help_title": "GUIDE & GLOSSARY (HOW TO READ FORM 4)",
        "help_text": """
- **Open-Market Buys:** The strongest signal. Insiders sell for many reasons (taxes, diversification, 10b5-1 plans), but they buy with their own cash for only one reason — they believe the stock is undervalued.
- **Cluster Buying:** Multiple insiders (e.g., CEO + CFO + Directors) buying within a short window. Historically a strong bullish conviction signal.
- **Sales & Options:** Routine small sales are often compensation-related. Focus on unusually large disposals by founders or C-suite executives.
        """,
        "db_select": "DATABASE",
        "custom_tick": "CUSTOM TICKER",
        "no_db": "SYS ERR: DATABASE INSIDER_4F_DB.CSV NOT FOUND.",
        "no_data": "NO DATA FOR THIS TICKER.",
        "buy": "BUY",
        "sell": "SELL",
        "opt": "OPTION",
        "all": "All",
        "filter_type": "TRANSACTION TYPE FILTER",
        "tab_over": "OVERVIEW & TRANSACTIONS",
        "tab_ai": "AI INSIDER ANALYSIS",
        "m_buys": "Total Buys ($)",
        "m_sells": "Total Sells ($)",
        "m_net": "Net Insider Flow ($)",
        "m_cnt": "Transactions",
        "m_ratio": "Buy / Sell Count",
        "reg_bull": "MANAGEMENT ACCUMULATION (Positive net insider flow)",
        "reg_bear": "DISTRIBUTION / SELLING (Sells outweigh buys)",
        "reg_neut": "NEUTRAL ACTIVITY",
        "chart_h": "INSIDER TRANSACTIONS TIMELINE (BUYS VS. SELLS IN USD)",
        "tbl_h": "DETAILED SEC FORM 4 FILINGS",
        "ai_no_key": "Configure GROQ_API_KEY in Secrets and select a model in Settings.",
        "ai_gen_btn": "Generate AI Insider Activity Analysis",
        "ai_spin": "AI is evaluating SEC Form 4 filings, insider roles & buy/sell conviction...",
        "ai_save": "Save to insiders_ai_archive.json (GitHub)",
        "ai_saved_ok": "Analysis saved to archive and synced to GitHub.",
        "ai_already_saved": "This analysis is already saved.",
        "ai_hide": "Hide analysis",
        "ai_saved_list": "SAVED INSIDER AI ANALYSES",
        "ai_load": "Load",
        "ai_del": "Delete",
        "ai_chat_h": "AI CONSULTATION ON INSIDER DATA",
        "ai_chat_ph": "Ask about specific insiders, purchase prices, or signal strength...",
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

def load_ins_archive():
    if os.path.exists(INS_ARCHIVE_FILE):
        try:
            with open(INS_ARCHIVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    return d
        except Exception:
            pass
    return []

def save_ins_archive(arch_list, commit_msg="Insiders AI: Aktualizace archivu"):
    with open(INS_ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(arch_list, f, indent=4, ensure_ascii=False)
    git_sync_file(INS_ARCHIVE_FILE, commit_msg)

def load_watchlist():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"portfolio": [], "watchlist": [], "settings": {}}

def clean_col_name(col):
    return " ".join(str(col).replace("\xa0", " ").split()).strip()

def parse_num_series(series):
    cleaned = (
        series.astype(str)
        .str.replace("\xa0", "", regex=False)
        .str.replace(r"[\$,\s+]", "", regex=True)
        .str.replace(r"^\((.*)\)$", r"-\1", regex=True)
        .replace({"": None, "nan": None, "None": None, "-": None, "—": None})
    )
    return pd.to_numeric(cleaned, errors="coerce")

def norm_type(val):
    v = " ".join(str(val).replace("\xa0", " ").lower().split()).strip()
    if not v or v == "nan":
        return "OTHER"
    if v.startswith(("p -", "p-", "p:", "p ")) or v in {"p", "buy", "purchase", "nákup", "nakup"} or "purchase" in v:
        return "BUY"
    if v.startswith(("s -", "s-", "s:", "s ")) or v in {"s", "sell", "sale", "prodej"} or "sale" in v:
        return "SELL"
    if v in {"oe", "option", "m", "opce"} or "option" in v:
        return "OPT"
    return "OTHER"

data = load_watchlist()
all_tickers = list(dict.fromkeys(data.get("portfolio", []) + data.get("watchlist", [])))
saved_settings = data.get("settings", {})

api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

for k, v in [("ins_ai_ctx", None), ("ins_ai_memo", None), ("ins_ai_saved_id", None), ("ins_ai_chat", [])]:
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

if not os.path.exists(FILE_PATH):
    st.error(_["no_db"])
else:
    df_all = pd.read_csv(FILE_PATH)
    df_all.columns = [clean_col_name(c) for c in df_all.columns]

    c1, c2 = st.columns([4, 2])
    ph_text = "Vyhledat..." if current_lang == "CZ" else "Search..."
    ph_db = "Vybrat..." if current_lang == "CZ" else "Select..."

    custom_tick = c1.text_input(_["custom_tick"], placeholder=ph_text)
    sel_tick = c2.selectbox(_["db_select"], all_tickers, index=None, placeholder=ph_db)

    final_tick = custom_tick.upper().strip() if custom_tick.strip() else sel_tick

    if final_tick:
        if st.session_state.ins_ai_ctx != final_tick:
            st.session_state.ins_ai_ctx = final_tick
            st.session_state.ins_ai_memo = None
            st.session_state.ins_ai_saved_id = None
            st.session_state.ins_ai_chat = []

        ticker_col = next((c for c in df_all.columns if c.lower() == "ticker"), None)
        df_filtered = df_all[df_all[ticker_col].astype(str).str.strip().str.upper() == final_tick].copy() if ticker_col else pd.DataFrame()

        if df_filtered.empty:
            st.info(_["no_data"])
        else:
            col_map = {c.lower(): c for c in df_filtered.columns}
            price_col = col_map.get("price")
            qty_col = col_map.get("qty") or col_map.get("shares")
            val_col = col_map.get("value") or col_map.get("amount") or col_map.get("total value")
            type_col = col_map.get("trade type") or col_map.get("type") or col_map.get("transaction")

            if price_col:
                df_filtered[price_col] = parse_num_series(df_filtered[price_col])
            if qty_col:
                df_filtered[qty_col] = parse_num_series(df_filtered[qty_col])
            if val_col:
                df_filtered[val_col] = parse_num_series(df_filtered[val_col])
            else:
                val_col = "Value"
                df_filtered[val_col] = pd.NA

            if price_col and qty_col:
                computed_val = df_filtered[qty_col].abs() * df_filtered[price_col].abs()
                missing_mask = df_filtered[val_col].isna() | (df_filtered[val_col] == 0)
                df_filtered.loc[missing_mask, val_col] = computed_val.loc[missing_mask]

            df_filtered[val_col] = pd.to_numeric(df_filtered[val_col], errors="coerce").fillna(0.0)

            if type_col:
                df_filtered["_type_key"] = df_filtered[type_col].apply(norm_type)
                type_disp_map = {"BUY": _["buy"], "SELL": _["sell"], "OPT": _["opt"]}
                df_filtered[type_col] = df_filtered.apply(
                    lambda r: type_disp_map.get(r["_type_key"], str(r[type_col]).upper()), axis=1
                )
            else:
                df_filtered["_type_key"] = "OTHER"

            buys_df = df_filtered[df_filtered["_type_key"] == "BUY"]
            sells_df = df_filtered[df_filtered["_type_key"] == "SELL"]
            tot_buy_val = float(buys_df[val_col].abs().sum())
            tot_sell_val = float(sells_df[val_col].abs().sum())
            net_flow = tot_buy_val - tot_sell_val
            cnt_buy, cnt_sell = len(buys_df), len(sells_df)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric(_["m_buys"], f"${tot_buy_val:,.0f}", f"{cnt_buy}x", delta_color="off")
            m2.metric(_["m_sells"], f"${tot_sell_val:,.0f}", f"{cnt_sell}x", delta_color="off")
            m3.metric(_["m_net"], f"${net_flow:+,.0f}")
            m4.metric(_["m_cnt"], f"{len(df_filtered):,}", f"{cnt_buy} / {cnt_sell}", delta_color="off")

            if net_flow > 0:
                b_bg, b_bd, b_txt = "rgba(34,197,94,0.10)", "#22C55E", _["reg_bull"]
            elif net_flow < 0:
                b_bg, b_bd, b_txt = "rgba(239,68,68,0.10)", "#EF4444", _["reg_bear"]
            else:
                b_bg, b_bd, b_txt = "rgba(161,161,170,0.10)", "#71717A", _["reg_neut"]

            st.markdown(
                f'<div class="ins-regime-bar" style="background:{b_bg}; border:1px solid {b_bd}; color:#F4F4F5;">'
                f'<span><b>{final_tick} NET INSIDER FLOW:</b> <span style="color:{b_bd}; font-weight:700;">${net_flow:+,.0f}</span></span>'
                f'<span style="color:#D4D4D8;">{b_txt}</span>'
                f'</div>',
                unsafe_allow_html=True
            )

            tab_over, tab_ai = st.tabs([_["tab_over"], _["tab_ai"]])

            with tab_over:
                date_col = next((c for c in df_filtered.columns if "trade date" in c.lower() or "date" in c.lower()), None)
                if date_col:
                    df_plot = df_filtered.copy()
                    df_plot["_dt"] = pd.to_datetime(df_plot[date_col], errors="coerce")
                    df_plot = df_plot.dropna(subset=["_dt"]).sort_values("_dt")
                    if not df_plot.empty:
                        st.markdown(f'<div class="ins-sec-label">{_["chart_h"]}</div>', unsafe_allow_html=True)
                        fig = go.Figure()
                        b_p = df_plot[df_plot["_type_key"] == "BUY"].groupby("_dt")[val_col].apply(lambda s: s.abs().sum())
                        s_p = df_plot[df_plot["_type_key"] == "SELL"].groupby("_dt")[val_col].apply(lambda s: -s.abs().sum())
                        if not b_p.empty:
                            fig.add_trace(go.Bar(x=b_p.index, y=b_p.values, name=_["buy"], marker_color="#22C55E"))
                        if not s_p.empty:
                            fig.add_trace(go.Bar(x=s_p.index, y=s_p.values, name=_["sell"], marker_color="#EF4444"))
                        fig.add_hline(y=0, line_width=1, line_color="#71717A")
                        fig.update_layout(
                            template="plotly_dark", paper_bgcolor="#0D0F12", plot_bgcolor="#0D0F12",
                            barmode="relative", height=320, margin=dict(l=0, r=0, t=10, b=0),
                            hovermode="x unified", yaxis=dict(showgrid=True, gridcolor="#1F2227", tickprefix="$")
                        )
                        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

                st.markdown(f'<div class="ins-sec-label">{_["tbl_h"]}</div>', unsafe_allow_html=True)
                f_opt = st.radio(_["filter_type"], [_["all"], _["buy"], _["sell"], _["opt"]], horizontal=True, label_visibility="collapsed")
                df_show = df_filtered.copy()
                if f_opt == _["buy"]:
                    df_show = df_show[df_show["_type_key"] == "BUY"]
                elif f_opt == _["sell"]:
                    df_show = df_show[df_show["_type_key"] == "SELL"]
                elif f_opt == _["opt"]:
                    df_show = df_show[df_show["_type_key"] == "OPT"]

                df_show = df_show.drop(columns=["_type_key"], errors="ignore")

                def style_trade(val):
                    if val in [_["buy"], "BUY", "NÁKUP"]:
                        return "color: #22C55E; font-weight: bold;"
                    if val in [_["sell"], "SELL", "PRODEJ"]:
                        return "color: #EF4444; font-weight: bold;"
                    return "color: #A1A1AA;"

                format_dict = {}
                if price_col and price_col in df_show.columns:
                    format_dict[price_col] = "${:,.2f}"
                if qty_col and qty_col in df_show.columns:
                    format_dict[qty_col] = "{:,.0f}"
                if val_col and val_col in df_show.columns:
                    format_dict[val_col] = "${:,.0f}"

                styled_df = df_show.style.format(format_dict, na_rep="-").map(
                    style_trade, subset=[type_col] if (type_col and type_col in df_show.columns) else []
                )
                st.dataframe(styled_df, use_container_width=True, hide_index=True)

            with tab_ai:
                if not api_key or not selected_model:
                    st.warning(_["ai_no_key"])
                else:
                    recent_records = df_filtered.drop(columns=["_type_key"], errors="ignore").head(25).to_dict("records")
                    ins_context = {
                        "ticker": final_tick,
                        "total_buys_usd": round(tot_buy_val, 0),
                        "total_sells_usd": round(tot_sell_val, 0),
                        "net_flow_usd": round(net_flow, 0),
                        "buy_count": cnt_buy,
                        "sell_count": cnt_sell,
                        "recent_filings": recent_records
                    }
                    ins_json_str = json.dumps(ins_context, ensure_ascii=False, default=str)

                    if st.button(_["ai_gen_btn"], type="primary", use_container_width=True):
                        now_dt = datetime.now(ZoneInfo("Europe/Prague"))
                        datum_str = now_dt.strftime("%d. %m. %Y %H:%M")
                        lang_instr = "výhradně spisovnou, přirozenou češtinou bez omáček" if current_lang == "CZ" else "in clean, concise institutional English"
                        prompt_ins = f"""Jsi seniorní akciový analytik specializující se na SEC Form 4 insider trading.
Vypracuj hutný rozbor insider transakcí pro **{final_tick}** {lang_instr} (rozsah 300–400 slov, začni rovnou bodem 1).

PŘÍSNÁ PRAVIDLA:
- Používej výhradně čísla, jména a role z přiloženého JSONu. Nic si nevymýšlej.

STRUKTURA VÝSTUPU:
1. **CELKOVÝ SIGNÁL & ČISTÝ TOK (BUY VS. SELL)**
  - Zhodnoť poměr nákupů (${tot_buy_val:,.0f}) vs. prodejů (${tot_sell_val:,.0f}) a zda jde o akumulaci, nebo rutinní distribuci.
2. **KLÍČOVÍ HRÁČI & CLUSTER AKTIVITA**
  - Vypíchni nejvýznamnější transakce (CEO, CFO, ředitelé), jejich nákupní/prodejní ceny a případné shlukování nákupů (cluster buying).
3. **INVESTIČNÍ ZÁVĚR**
  - 2–3 konkrétní body, jak tento insider signál zapadá do fundamentálního a pozičního rozhodování.

SUROVÁ DATA FORM 4:
{ins_json_str}"""
                        with st.spinner(_["ai_spin"]):
                            try:
                                memo_txt = call_llm_api([{"role": "user", "content": prompt_ins}], api_key, model_provider, selected_model, temperature=0.2, timeout=35, max_tokens=1500)
                                rep_id = f"{now_dt.strftime('%Y%m%d_%H%M%S')}_INS_{final_tick}"
                                st.session_state.ins_ai_memo = {
                                    "id": rep_id,
                                    "datum": datum_str,
                                    "ticker": final_tick,
                                    "hlavni_nadpis": f"Insider AI Rozbor: {final_tick} ({datum_str})",
                                    "obsah": memo_txt,
                                    "chat": []
                                }
                                st.session_state.ins_ai_saved_id = None
                                st.session_state.ins_ai_chat = []
                            except Exception as e:
                                st.error(f"AI Error: {e}")

                    if st.session_state.ins_ai_memo:
                        mo = st.session_state.ins_ai_memo
                        with st.container(border=True):
                            st.markdown(
                                f'<div class="ins-memo-meta">{mo["datum"]}  ·  AI INSIDER ROZBOR  ·  {mo["ticker"]}</div>',
                                unsafe_allow_html=True
                            )
                            st.markdown(mo["obsah"])

                        saved_chat_len = len(mo.get("chat", []))
                        curr_chat_len = len(st.session_state.ins_ai_chat)
                        has_unsaved_chat = (st.session_state.ins_ai_saved_id == mo["id"] and curr_chat_len != saved_chat_len)

                        ca1, ca2 = st.columns([4, 1.2])
                        with ca1:
                            if st.session_state.ins_ai_saved_id == mo["id"] and not has_unsaved_chat:
                                st.info(_["ai_already_saved"])
                            else:
                                btn_lbl = f"Aktualizovat Analýzu + Chat ({curr_chat_len} zpráv) na GitHub" if has_unsaved_chat else _["ai_save"]
                                if st.button(btn_lbl, key="save_ins_ai_btn"):
                                    arch = load_ins_archive()
                                    mo["chat"] = list(st.session_state.ins_ai_chat)
                                    idx_ex = next((i for i, x in enumerate(arch) if x.get("id") == mo["id"]), None)
                                    if idx_ex is not None:
                                        arch[idx_ex] = mo
                                    else:
                                        arch.insert(0, mo)
                                    save_ins_archive(arch, commit_msg=f"Insiders AI: Uložen rozbor {mo['ticker']}")
                                    st.session_state.ins_ai_memo = mo
                                    st.session_state.ins_ai_saved_id = mo["id"]
                                    st.success(_["ai_saved_ok"])
                        with ca2:
                            if st.button(_["ai_hide"], use_container_width=True, key="hide_ins_ai_btn"):
                                st.session_state.ins_ai_memo = None
                                st.session_state.ins_ai_saved_id = None
                                st.rerun()

                    c_ch1, c_ch2 = st.columns([5, 1.2])
                    c_ch1.markdown(f'<div class="ins-sec-label">{_["ai_chat_h"]}</div>', unsafe_allow_html=True)
                    if st.session_state.ins_ai_chat:
                        if c_ch2.button(_["ai_clr_chat"], use_container_width=True, key="clr_ins_chat"):
                            st.session_state.ins_ai_chat = []
                            st.rerun()

                    for msg in st.session_state.ins_ai_chat:
                        with st.chat_message(msg["role"]):
                            st.markdown(msg["content"])

                    if q_ins := st.chat_input(_["ai_chat_ph"], key="ins_ai_chat_in"):
                        st.session_state.ins_ai_chat.append({"role": "user", "content": q_ins})
                        with st.chat_message("user"):
                            st.markdown(q_ins)
                        with st.chat_message("assistant"):
                            with st.spinner(_["ai_spin"]):
                                lang_rep = "Odpovídej čistou češtinou, věcně a s přesnými čísly." if current_lang == "CZ" else "Answer in clean, concise English with exact numbers."
                                msgs = [{"role": "system", "content": f"Jsi Senior Equity Analyst pro SEC Form 4. Data: {ins_json_str}. {lang_rep}"}]
                                for m in st.session_state.ins_ai_chat[-6:-1]:
                                    msgs.append({"role": m["role"], "content": m["content"]})
                                msgs.append({"role": "user", "content": q_ins})
                                try:
                                    ans = call_llm_api(msgs, api_key, model_provider, selected_model, temperature=0.2, timeout=30, max_tokens=1000)
                                except Exception as e:
                                    ans = f"AI Error ({e})."
                                st.markdown(ans)
                        if not ans.startswith("AI Error"):
                            st.session_state.ins_ai_chat.append({"role": "assistant", "content": ans})
                            st.rerun()

                    all_ins_arch = load_ins_archive()
                    if all_ins_arch:
                        st.markdown("---")
                        st.markdown(f'<div class="ins-sec-label">{_["ai_saved_list"]} · {len(all_ins_arch)}</div>', unsafe_allow_html=True)
                        for sm in all_ins_arch:
                            chat_cnt = len(sm.get("chat", []))
                            chat_tag = f" · {chat_cnt} zpráv" if chat_cnt > 0 else ""
                            sc1, sc2, sc3 = st.columns([5, 1, 1])
                            sc1.markdown(f"`{sm.get('datum', '')}` · **{sm.get('hlavni_nadpis', '')}**{chat_tag}")
                            if sc2.button(_["ai_load"], key=f"load_ins_{sm.get('id')}", use_container_width=True):
                                st.session_state.ins_ai_memo = sm
                                st.session_state.ins_ai_saved_id = sm.get("id")
                                st.session_state.ins_ai_chat = list(sm.get("chat", []))
                                st.rerun()
                            if sc3.button(_["ai_del"], key=f"del_ins_{sm.get('id')}", use_container_width=True):
                                new_arch = [r for r in all_ins_arch if r.get("id") != sm.get("id")]
                                save_ins_archive(new_arch, commit_msg=f"Insiders AI: Smazán rozbor {sm.get('ticker', '')}")
                                if st.session_state.ins_ai_memo and st.session_state.ins_ai_memo.get("id") == sm.get("id"):
                                    st.session_state.ins_ai_memo = None
                                    st.session_state.ins_ai_chat = []
                                st.rerun()