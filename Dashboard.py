import streamlit as st
import pandas as pd
import yfinance as yf
import json
import os
import sys
import subprocess
import plotly.graph_objects as go

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL", layout="wide", initial_sidebar_state="collapsed")

# --- DIRECTORY MANAGEMENT ---
aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")

import menu
menu.vykresli_menu()

# --- INSTITUTIONAL DARK CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
.dash-sec-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 10px 0 14px 0;
}
.dash-card {
    background-color: #0D0F12;
    border: 1px solid #1F2227;
    border-radius: 6px;
    padding: 12px 14px;
    margin-bottom: 12px;
}
.dash-tick {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.80rem;
    font-weight: 600;
    color: #A1A1AA;
    letter-spacing: 0.04em;
}
.dash-price {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.25rem;
    font-weight: 700;
    color: #F4F4F5;
    margin: 4px 0 2px 0;
}
.dash-chg {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

current_lang = st.session_state.get("lang", "CZ")

# --- DICTIONARY ---
t = {
    "CZ": {
        "title": "POKORNY TERMINAL",
        "desc": "PŘEHLED PORTFOLIA, WATCHLISTU, INTERAKTIVNÍ CHARTING A SPRÁVA TICKERŮ.",
        "tab_port": "PORTFOLIO",
        "tab_watch": "WATCHLIST",
        "tab_chart": "CHARTING",
        "tab_set": "SYSTÉMOVÁ KONFIGURACE",
        "curr_pos": "AKTUÁLNÍ POZICE",
        "radar": "SLEDOVANÉ TITULY (RADAR)",
        "no_data": "ŽÁDNÁ DATA",
        "err": "ERR",
        "port_tickers": "TICKERY (PORTFOLIO)",
        "watch_tickers": "TICKERY (WATCHLIST)",
        "commit": "ULOŽIT ZMĚNY",
        "success": "SYSTÉM AKTUALIZOVÁN A ULOŽEN NA GITHUB",
        "db_select": "DATABÁZE",
        "db_ph": "Vybrat...",
        "custom_tick": "VLASTNÍ TICKER",
        "search_ph": "Vyhledat...",
        "chart_type": "TYP GRAFU",
        "interval": "INTERVAL",
        "loading": "STAHOVÁNÍ DAT...",
        "err_data": "DATA NEJSOU DOSTUPNÁ.",
        "refresh": "Obnovit ceny"
    },
    "EN": {
        "title": "POKORNY TERMINAL",
        "desc": "PORTFOLIO OVERVIEW, WATCHLIST, INTERACTIVE CHARTING & TICKER MANAGEMENT.",
        "tab_port": "PORTFOLIO",
        "tab_watch": "WATCHLIST",
        "tab_chart": "CHARTING",
        "tab_set": "SYSTEM CONFIG",
        "curr_pos": "CURRENT POSITIONS",
        "radar": "WATCHLIST (RADAR)",
        "no_data": "NO DATA AVAILABLE",
        "err": "ERR",
        "port_tickers": "PORTFOLIO TICKERS",
        "watch_tickers": "WATCHLIST TICKERS",
        "commit": "COMMIT CHANGES",
        "success": "SYSTEM UPDATED AND SAVED TO GITHUB",
        "db_select": "DATABASE",
        "db_ph": "Select...",
        "custom_tick": "CUSTOM TICKER",
        "search_ph": "Search...",
        "chart_type": "CHART TYPE",
        "interval": "INTERVAL",
        "loading": "LOADING DATA...",
        "err_data": "DATA NOT AVAILABLE.",
        "refresh": "Refresh Prices"
    }
}
_ = t.get(current_lang, t["CZ"])

c_hdr1, c_hdr2 = st.columns([5, 1])
c_hdr1.title(_["title"])
c_hdr1.caption(_["desc"])

def load_data():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return {"portfolio": data, "watchlist": [], "superinvestors": []}
                return data
        except Exception as e:
            st.error(f"Kritická chyba při čtení watchlist.json: {e}")
            st.stop()
    st.error(f"Soubor watchlist.json nebyl nalezen na cestě: {WATCHLIST_FILE}")
    st.stop()

def save_data(updated_data):
    full_data = {}
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                full_data = json.load(f)
        except Exception:
            pass

    if not isinstance(full_data, dict):
        full_data = {}

    full_data["portfolio"] = updated_data.get("portfolio", [])
    full_data["watchlist"] = updated_data.get("watchlist", [])

    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(full_data, f, indent=4, ensure_ascii=False)

    try:
        if "GITHUB_TOKEN" in st.secrets:
            token = st.secrets["GITHUB_TOKEN"]
            owner = st.secrets["GITHUB_OWNER"]
            repo = st.secrets["GITHUB_REPO"]
            remote_url = f"https://{owner}:{token}@github.com/{owner}/{repo}.git"

            subprocess.run(["git", "config", "--global", "user.email", "bot@pokornyterminal.cz"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "config", "--global", "user.name", "Terminal Bot"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "pull", "--rebase", remote_url, "main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "add", WATCHLIST_FILE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "commit", "-m", "Automatická úprava portfolia/watchlistu z Dashboardu"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "push", remote_url, "HEAD:main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

@st.cache_data(ttl=300, show_spinner=False)
def fetch_quotes_batch(tickers_tuple):
    out = {}
    if not tickers_tuple:
        return out
    t_list = list(tickers_tuple)
    try:
        df = yf.download(t_list, period="5d", interval="1d", group_by="ticker", progress=False, threads=True)
        for tk in t_list:
            try:
                sub = df[tk]["Close"].dropna() if len(t_list) > 1 else df["Close"].dropna()
                if len(sub) >= 2:
                    curr, prev = float(sub.iloc[-1]), float(sub.iloc[-2])
                    out[tk] = (curr, curr - prev, ((curr / prev) - 1.0) * 100.0 if prev else 0.0)
                elif len(sub) == 1:
                    out[tk] = (float(sub.iloc[-1]), 0.0, 0.0)
            except Exception:
                pass
    except Exception:
        pass
    return out

with c_hdr2:
    st.markdown('<div style="padding-top:22px;"></div>', unsafe_allow_html=True)
    if st.button(_["refresh"], use_container_width=True):
        fetch_quotes_batch.clear()
        st.rerun()

st.markdown("---")

data = load_data()
port_list = data.get("portfolio", [])
watch_list = data.get("watchlist", [])
all_unique_tickers = tuple(dict.fromkeys(port_list + watch_list))

with st.spinner(_["loading"]):
    quotes_map = fetch_quotes_batch(all_unique_tickers)

def display_tickers(ticker_list, title):
    st.markdown(f'<div class="dash-sec-label">{title} · {len(ticker_list)}</div>', unsafe_allow_html=True)
    if not ticker_list:
        st.caption(_["no_data"])
        return
    cols = st.columns(6)
    for i, ticker in enumerate(ticker_list):
        col = cols[i % 6]
        q = quotes_map.get(ticker)
        if q:
            curr, chg_abs, chg_pct = q
            clr = "#22C55E" if chg_abs > 0 else ("#EF4444" if chg_abs < 0 else "#A1A1AA")
            card_html = (
                f'<div class="dash-card">'
                f'<div class="dash-tick">{ticker}</div>'
                f'<div class="dash-price">{curr:,.2f}</div>'
                f'<div class="dash-chg" style="color:{clr};">{chg_abs:+.2f} ({chg_pct:+.2f}%)</div>'
                f'</div>'
            )
        else:
            card_html = (
                f'<div class="dash-card">'
                f'<div class="dash-tick">{ticker}</div>'
                f'<div class="dash-price">N/A</div>'
                f'<div class="dash-chg" style="color:#71717A;">—</div>'
                f'</div>'
            )
        col.markdown(card_html, unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([_["tab_port"], _["tab_watch"], _["tab_chart"], _["tab_set"]])

with tab1:
    display_tickers(port_list, _["curr_pos"])

with tab2:
    display_tickers(watch_list, _["radar"])

with tab3:
    all_tickers = list(all_unique_tickers)

    c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
    custom_tick = c1.text_input(_["custom_tick"], value="", placeholder=_["search_ph"])
    sel_tick = c2.selectbox(_["db_select"], all_tickers, index=None, placeholder=_["db_ph"])

    final_tick = custom_tick.upper().strip() if custom_tick.strip() else sel_tick

    chart_type = c3.selectbox(_["chart_type"], ["Candlestick", "Line"])
    interval_display = c4.selectbox(_["interval"], ["1M", "5M", "15M", "1H", "4H", "1D", "1W", "1MO"], index=5)

    sc1, sc2, _sp = st.columns([1, 1, 4])
    show_sma50 = sc1.checkbox("SMA 50", value=True, key="dash_sma50")
    show_sma200 = sc2.checkbox("SMA 200", value=True, key="dash_sma200")

    if final_tick:
        yf_interval_map = {"1M": "1m", "5M": "5m", "15M": "15m", "1H": "1h", "4H": "1h", "1D": "1d", "1W": "1wk", "1MO": "1mo"}
        period_map = {"1m": "7d", "5m": "60d", "15m": "60d", "1h": "730d", "1d": "max", "1wk": "max", "1mo": "max"}

        yf_int = yf_interval_map[interval_display]

        with st.spinner(f"{_['loading']} {final_tick}..."):
            df_c = yf.download(final_tick, period=period_map[yf_int], interval=yf_int, progress=False)

        if not df_c.empty:
            if isinstance(df_c.columns, pd.MultiIndex):
                df_c.columns = df_c.columns.get_level_values(0)

            if df_c.index.tz is None:
                df_c.index = df_c.index.tz_localize('UTC').tz_convert('Europe/Prague')
            else:
                df_c.index = df_c.index.tz_convert('Europe/Prague')
            df_c.index = df_c.index.tz_localize(None)

            if interval_display == "4H":
                df_c = df_c.resample('4h').agg({
                    'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last'
                }).dropna()

            r_breaks = [dict(bounds=["sat", "mon"])]
            if interval_display in ["1M", "5M", "15M", "1H", "4H"]:
                r_breaks.append(dict(bounds=[22, 15.5], pattern="hour"))

            fig = go.Figure()
            if chart_type == "Candlestick":
                fig.add_trace(go.Candlestick(
                    x=df_c.index, open=df_c['Open'], high=df_c['High'], low=df_c['Low'], close=df_c['Close'],
                    name=final_tick,
                    increasing_line_color='#22C55E', decreasing_line_color='#EF4444'
                ))
            else:
                fig.add_trace(go.Scatter(x=df_c.index, y=df_c['Close'], mode='lines', line=dict(color='#3B82F6', width=2), name=final_tick))

            if show_sma50 and len(df_c) >= 50:
                fig.add_trace(go.Scatter(x=df_c.index, y=df_c['Close'].rolling(50).mean(), mode='lines', name='SMA 50', line=dict(color='#F59E0B', width=1.2)))
            if show_sma200 and len(df_c) >= 200:
                fig.add_trace(go.Scatter(x=df_c.index, y=df_c['Close'].rolling(200).mean(), mode='lines', name='SMA 200', line=dict(color='#A855F7', width=1.4)))

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0D0F12",
                plot_bgcolor="#0D0F12",
                margin=dict(l=0, r=60, t=20, b=0),
                height=680,
                xaxis_rangeslider_visible=False,
                dragmode='pan',
                hovermode='x',
                yaxis=dict(
                    side='right',
                    fixedrange=False,
                    tickformat=".2f",
                    gridcolor="#1F2227",
                    showspikes=True,
                    spikemode='across',
                    spikethickness=1,
                    spikedash='solid',
                    spikecolor='#71717A'
                ),
                xaxis=dict(
                    fixedrange=False,
                    showgrid=False,
                    showspikes=True,
                    spikemode='across',
                    spikethickness=1,
                    spikedash='solid',
                    spikecolor='#71717A',
                    rangebreaks=r_breaks
                )
            )

            st.plotly_chart(fig, use_container_width=True, config={'scrollZoom': True, 'displayModeBar': False})
        else:
            st.error(_["err_data"])

with tab4:
    col1, col2 = st.columns(2)
    with col1:
        port_text = st.text_area(_["port_tickers"], "\n".join(port_list), height=300)
    with col2:
        watch_text = st.text_area(_["watch_tickers"], "\n".join(watch_list), height=300)

    st.markdown("---")
    if st.button(_["commit"], type="primary", use_container_width=True):
        data["portfolio"] = [tk.strip().upper() for tk in port_text.split('\n') if tk.strip()]
        data["watchlist"] = [tk.strip().upper() for tk in watch_text.split('\n') if tk.strip()]
        save_data(data)
        fetch_quotes_batch.clear()
        st.success(_["success"])