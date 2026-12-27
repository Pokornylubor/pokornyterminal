import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import json
import os
import sys
import re
import hashlib
import random
import subprocess
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | AI RADAR", layout="wide", initial_sidebar_state="collapsed")

aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)

import menu
menu.vykresli_menu()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
]

def get_headers(is_html=False):
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" if is_html else "application/rss+xml, application/xml, text/xml, */*",
        "Accept-Language": "en-US,en;q=0.9"
    }

# --- EDITORIAL DARK CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

.news-card {
    width: 100%;
    margin: 10px 0 18px 0;
    padding: 24px 28px;
    background-color: #0D0F12;
    border: 1px solid #1F2227;
    border-radius: 8px;
}
.news-time {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    color: #71717A;
    margin-bottom: 6px;
}
.news-title {
    font-family: 'Inter', sans-serif;
    font-size: 1.55rem;
    font-weight: 700;
    color: #F4F4F5;
    line-height: 1.28;
    letter-spacing: -0.015em;
    margin: 0 0 8px 0;
}
.news-sub {
    font-size: 0.78rem;
    color: #71717A;
    margin-bottom: 14px;
}
.news-body {
    font-size: 0.96rem;
    line-height: 1.68;
    color: #D4D4D8;
    margin: 0 0 16px 0;
}
.news-pill-row {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 8px;
}
.news-cat-pill {
    font-family: 'Inter', sans-serif;
    font-size: 0.74rem;
    font-weight: 600;
    color: #E4E4E7;
    background-color: #181B20;
    border: 1px solid #272A30;
    padding: 2px 9px;
    border-radius: 4px;
}
.news-score-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    font-weight: 600;
    padding: 2px 9px;
    border-radius: 4px;
}
.badge-ptf {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 700;
    color: #38BDF8;
    background: rgba(56,189,248,0.14);
    border: 1px solid rgba(56,189,248,0.35);
    padding: 1px 6px;
    border-radius: 3px;
}
.badge-wl {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 700;
    color: #FBBF24;
    background: rgba(251,191,36,0.14);
    border: 1px solid rgba(251,191,36,0.35);
    padding: 1px 6px;
    border-radius: 3px;
}
.badge-imp-high {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 700;
    color: #F87171;
    background: rgba(239,68,68,0.15);
    padding: 1px 6px;
    border-radius: 3px;
}
.news-caption {
    font-size: 0.80rem;
    color: #71717A;
    margin-bottom: 16px;
}
.news-ai-box {
    background-color: #12151A;
    border: 1px solid #22262E;
    border-radius: 6px;
    padding: 18px 22px;
    margin-top: 10px;
}
.news-ai-hdr {
    font-size: 0.92rem;
    font-weight: 700;
    color: #F4F4F5;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.news-ai-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 600;
    color: #60A5FA;
    background: rgba(59,130,246,0.14);
    padding: 2px 7px;
    border-radius: 4px;
}
.news-sec-lbl {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 12px 0 4px 0;
}
.news-sec-txt {
    font-size: 0.93rem;
    line-height: 1.62;
    color: #E4E4E7;
    margin: 0;
}
.news-feed-row {
    padding: 11px 14px;
    border-bottom: 1px solid #1F2227;
}
.news-feed-title {
    font-size: 1.00rem;
    font-weight: 600;
    color: #F4F4F5;
    margin-top: 3px;
}
.brief-article {
    width: 100%;
    margin: 12px 0 24px 0;
    padding: 28px 32px;
    background-color: #0D0F12;
    border: 1px solid #1F2227;
    border-radius: 8px;
}
.brief-meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: #71717A;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 10px;
}
.brief-headline {
    font-family: 'Inter', sans-serif;
    font-size: 1.72rem;
    font-weight: 700;
    color: #F4F4F5;
    line-height: 1.25;
    margin: 0 0 14px 0;
}
.brief-badge {
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 3px;
    margin-bottom: 14px;
}
.brief-tape {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 4px 0 16px 0;
}
.brief-tape-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    color: #E4E4E7;
    background-color: #14171C;
    border: 1px solid #242830;
    padding: 4px 10px;
    border-radius: 4px;
}
.brief-divider { border: none; border-top: 1px solid #1F2227; margin: 18px 0; }
.brief-sec-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: #9CA3AF;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    margin: 22px 0 8px 0;
}
.brief-body {
    font-size: 0.97rem;
    line-height: 1.72;
    color: #D4D4D8;
    margin: 0;
}
.brief-ptf-box {
    background-color: #11151C;
    border-left: 3px solid #38BDF8;
    border-radius: 4px;
    padding: 14px 18px;
    margin-top: 10px;
}
.brief-lib-row { padding: 14px 0; border-bottom: 1px solid #1F2227; }
.brief-lib-title { font-size: 1.06rem; font-weight: 600; color: #F4F4F5; margin-top: 4px; }
</style>
""", unsafe_allow_html=True)

current_lang = st.session_state.get("lang", "CZ")

WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")
ARCHIVE_FILE = os.path.join(hlavni_slozka, "ai_radar_archive.json")

# --- DICTIONARY ---
t = {
    "CZ": {
        "title": "AI ZPRÁVY & SENTIMENT",
        "desc": "ŽIVÝ MONITOR TRŽNÍCH ZPRÁV, S&P 500 RISK-ON / RISK-OFF SKÓRE, 30MIN MINUTOVÁ REAKCE TRHU A SYNTÉZY.",
        "tab_live": "ŽIVÝ RADAR",
        "tab_gen": "MARKET BRIEF (SOUHRN)",
        "tab_lib": "ARCHIV REPORTŮ",
        "refresh_btn": "Obnovit",
        "scan_btn": "AI Sken (Top 25)",
        "scan_spin": "AI vyhodnocuje sentiment a dopad 25 nejnovějších zpráv...",
        "filter_lbl": "FILTR ZPRÁV",
        "time_lbl": "ČASOVÉ OKNO",
        "search_lbl": "HLEDAT",
        "search_ph": "Vyhledat...",
        "noise_exp": "Filtr šumu (blokovaná slova a skryté zprávy)",
        "noise_inp": "Vlastní blokovaná slova (oddělená čárkou):",
        "noise_ph": "Zadat...",
        "noise_reset": "Obnovit skryté zprávy",
        "m_total": "Relevantní zprávy",
        "m_fresh": "Čerstvé (< 3h)",
        "m_wl": "Portfolio / Watchlist",
        "m_sent": "S&P 500 Sentiment",
        "feed_count": "Zobrazeno {shown} z {total} relevantních tržních zpráv",
        "ticker_match_info": "Zobrazeny zprávy pro ticker **{tkr}** ({name})",
        "load_more": "Načíst dalších 50 zpráv",
        "sent_mgr_exp": "Spravovat zprávy v celkovém sentimentu ({cnt})",
        "sent_include": "Započítat do celkového S&P 500 sentimentu",
        "sent_remove": "Odebrat",
        "sent_excluded_tag": "(vypnuto)",
        "open_card": "AI Rozbor →",
        "open_cached": "Otevřít kartu →",
        "back_feed": "← Zpět na živý přehled zpráv",
        "btn_tr_other": "Strojový překlad → EN",
        "btn_tr_back": "Zpět do CZ",
        "orig_exp": "Zobrazit originál článku",
        "card_sub": "Strojový překlad & AI extrakce",
        "card_src_link": "Otevřít zdrojový článek ↗",
        "score_desc": "Změřený dopad na S&P 500 sentiment. Kladné hodnoty podporují Risk-On, záporné Risk-Off.",
        "ai_expl_hdr": "AI vysvětlení",
        "what_happened": "CO SE STALO",
        "why_sp500": "PROČ TO HÝBE TRHEM S&P 500",
        "why_move": "PROČ TO HÝBE TRHEM (FUNDAMENT)",
        "how_reacted": "JAK TRH REAGOVAL",
        "react_pending": "Doplní se 30 minut po zprávě z minutových cen.",
        "watch_next": "CO SLEDOVAT DÁL (KATALYZÁTORY)",
        "sec_exec": "HLAVNÍ OBRAZ TRHU (EXECUTIVE SUMMARY)",
        "sec_macro": "MAKRO, CENTRÁLNÍ BANKY & SAZBY",
        "sec_eq": "AKCIE, SEKTORY & VÝSLEDKY",
        "sec_geo": "GEOPOLITIKA, KOMODITY & MĚNY",
        "sec_ptf": "DOPAD NA TVÉ PORTFOLIO & WATCHLIST",
        "ask_news_h": "Vaše otázky k této zprávě",
        "ask_news_sub": "Zeptejte se, proč pohnula trhem, jak reagovaly ceny nebo co k tématu zaznělo v posledních dnech.",
        "ask_news_ph": "Zeptat se AI na tuto zprávu...",
        "save_card": "Uložit zprávu do Archivu (GitHub)",
        "mode_lbl": "REŽIM ANALÝZY",
        "mode_macro": "GLOBÁLNÍ MARKET BRIEF (Kompletní přehled trhu & světa)",
        "mode_stock": "AKCIE (Ticker)",
        "macro_custom": "VOLITELNÉ VLASTNÍ ZAMĚŘENÍ (nechte prázdné pro kompletní globální přehled)",
        "macro_ph": "Vyhledat...",
        "tick_db": "DATABÁZE",
        "tick_cust": "VLASTNÍ TICKER",
        "tick_ph": "Vyhledat...",
        "db_ph": "Vybrat...",
        "btn_ai_global": "Vygenerovat kompletní Globální Market Brief",
        "btn_ai_stock": "Vygenerovat AI report pro akcii",
        "btn_save": "Uložit do Archivu (GitHub)",
        "saved_ok": "Uloženo do Archivu a synchronizováno na GitHub.",
        "already_saved": "Již uloženo v Archivu.",
        "spin_search": "Stahování tržních zpráv z CNBC, WSJ, MarketWatch, Seeking Alpha, Investing.com, Fed, Reuters, Yahoo & Watchlistu...",
        "spin_ticker_search": "Stahování čerstvých zpráv přímo pro {tkr}...",
        "spin_ai": "AI analyzuje zprávu, počítá S&P 500 skóre a měří minutovou reakci trhu...",
        "spin_brief_ai": "AI syntetizuje globální trhy, makro, geopolitiku, komodity a dopad na tvé portfolio...",
        "spin_chat": "AI formuluje odpověď...",
        "err_api": "AI API klíč nebo model nebyl nalezen. Zkontrolujte GROQ_API_KEY v Secrets a Nastavení.",
        "err_ai": "Chyba AI enginu:",
        "err_news": "Žádné odpovídající tržní zprávy nebyly nalezeny.",
        "sources": "Zdrojové zprávy použité pro syntézu",
        "no_title": "Bez titulku",
        "no_time": "Neznámý čas",
        "chat_h": "Dotazy k tomuto reportu",
        "chat_ph": "Zeptejte se na detaily...",
        "lib_empty": "Archiv je zatím prázdný.",
        "lib_filter": "FILTR",
        "lib_all": "Vše",
        "lib_macro_lbl": "MARKET BRIEF",
        "lib_stock_lbl": "AKCIE",
        "lib_card_lbl": "ZPRÁVA (AI)",
        "lib_saved_h": "ULOŽENÉ ZPRÁVY A REPORTY",
        "lib_search": "HLEDAT V ARCHIVU",
        "lib_search_ph": "Vyhledat...",
        "lib_open": "Číst →",
        "lib_del": "Smazat",
        "lib_deleted": "Odstraněno z Archivu.",
        "lib_back": "← Zpět do Archivu",
        "global_topic_lbl": "Globální trhy, Makro & Geopolitika",
        "time_opts": {"ALL": "Vše", "6H": "Posledních 6h", "24H": "Posledních 24h", "72H": "Posledních 72h"},
        "filter_map": {
            "ALL": "Vše",
            "WATCHLIST": "Moje Portfolio & Watchlist",
            "EQUITIES": "Firmy",
            "TRADE": "Obchodní války & Geopolitika",
            "MACRO": "Makro & Centrální banky",
            "COMMODITIES": "Komodity",
            "MARKET": "Trh"
        }
    },
    "EN": {
        "title": "AI NEWS & SENTIMENT",
        "desc": "REAL-TIME MARKET NEWS MONITOR, S&P 500 RISK-ON / RISK-OFF SCORE & 30-MIN MARKET REACTION.",
        "tab_live": "LIVE RADAR",
        "tab_gen": "MARKET BRIEF (SYNTHESIS)",
        "tab_lib": "REPORT ARCHIVE",
        "refresh_btn": "Refresh",
        "scan_btn": "AI Scan (Top 25)",
        "scan_spin": "AI is scoring sentiment & impact for the latest 25 articles...",
        "filter_lbl": "NEWS FILTER",
        "time_lbl": "TIMEFRAME",
        "search_lbl": "SEARCH",
        "search_ph": "Search...",
        "noise_exp": "Noise filter (blocked keywords & hidden news)",
        "noise_inp": "Custom blocked keywords (comma-separated):",
        "noise_ph": "Enter...",
        "noise_reset": "Restore hidden news",
        "m_total": "Relevant News",
        "m_fresh": "Fresh (< 3h)",
        "m_wl": "Portfolio / Watchlist",
        "m_sent": "S&P 500 Sentiment",
        "feed_count": "Showing {shown} of {total} relevant market articles",
        "ticker_match_info": "Showing news for ticker **{tkr}** ({name})",
        "load_more": "Load 50 more articles",
        "sent_mgr_exp": "Manage news in cumulative sentiment ({cnt})",
        "sent_include": "Include in cumulative S&P 500 sentiment",
        "sent_remove": "Remove",
        "sent_excluded_tag": "(excluded)",
        "open_card": "AI Brief →",
        "open_cached": "Open Card →",
        "back_feed": "← Back to live news feed",
        "btn_tr_other": "Machine Translation → CZ",
        "btn_tr_back": "Back to EN",
        "orig_exp": "Show original article",
        "card_sub": "AI Summary & Extraction",
        "card_src_link": "Open source article ↗",
        "score_desc": "Measured impact on S&P 500 sentiment. Positive values support Risk-On, negative Risk-Off.",
        "ai_expl_hdr": "AI Explanation",
        "what_happened": "WHAT HAPPENED",
        "why_sp500": "WHY IT MOVES THE S&P 500",
        "why_move": "WHY IT MOVES THE MARKET (FUNDAMENTALS)",
        "how_reacted": "HOW THE MARKET REACTED",
        "react_pending": "Populates 30 minutes after the news from 1-minute prices.",
        "watch_next": "WHAT TO WATCH NEXT (CATALYSTS)",
        "sec_exec": "EXECUTIVE SUMMARY & MARKET REGIME",
        "sec_macro": "MACRO, CENTRAL BANKS & RATES",
        "sec_eq": "EQUITIES, SECTORS & EARNINGS",
        "sec_geo": "GEOPOLITICS, COMMODITIES & FX",
        "sec_ptf": "PORTFOLIO & WATCHLIST IMPACT",
        "ask_news_h": "Your questions about this news",
        "ask_news_sub": "Ask why it moved the market, how prices reacted, or recent context.",
        "ask_news_ph": "Ask AI about this news...",
        "save_card": "Save news card to Archive (GitHub)",
        "mode_lbl": "ANALYSIS MODE",
        "mode_macro": "GLOBAL MARKET BRIEF (Full Market & Macro Synthesis)",
        "mode_stock": "EQUITY (Ticker)",
        "macro_custom": "OPTIONAL CUSTOM FOCUS (leave blank for full global market synthesis)",
        "macro_ph": "Search...",
        "tick_db": "DATABASE",
        "tick_cust": "CUSTOM TICKER",
        "tick_ph": "Search...",
        "db_ph": "Select...",
        "btn_ai_global": "Generate Full Global Market Brief",
        "btn_ai_stock": "Generate Equity AI Report",
        "btn_save": "Save to Archive (GitHub)",
        "saved_ok": "Saved to Archive and synced to GitHub.",
        "already_saved": "Already saved in Archive.",
        "spin_search": "Fetching market news from CNBC, WSJ, MarketWatch, Seeking Alpha, Investing.com, Fed, Reuters, Yahoo & Watchlist...",
        "spin_ticker_search": "Fetching live news directly for {tkr}...",
        "spin_ai": "AI is analyzing article, scoring S&P 500 impact & checking 1m prices...",
        "spin_brief_ai": "AI is synthesizing global markets, macro, geopolitics, commodities & portfolio impact...",
        "spin_chat": "AI is formulating response...",
        "err_api": "AI API key or model not found. Check GROQ_API_KEY in Secrets and Settings.",
        "err_ai": "AI Engine Error:",
        "err_news": "No matching market news found.",
        "sources": "Source news used for synthesis",
        "no_title": "No Title",
        "no_time": "Unknown Time",
        "chat_h": "Questions about this report",
        "chat_ph": "Ask for details...",
        "lib_empty": "Archive is empty.",
        "lib_filter": "FILTER",
        "lib_all": "All",
        "lib_macro_lbl": "MARKET BRIEF",
        "lib_stock_lbl": "EQUITY",
        "lib_card_lbl": "AI NEWS CARD",
        "lib_saved_h": "SAVED NEWS & REPORTS",
        "lib_search": "SEARCH ARCHIVE",
        "lib_search_ph": "Search...",
        "lib_open": "Read →",
        "lib_del": "Delete",
        "lib_deleted": "Removed from Archive.",
        "lib_back": "← Back to Archive",
        "global_topic_lbl": "Global Markets, Macro & Geopolitics",
        "time_opts": {"ALL": "All", "6H": "Last 6h", "24H": "Last 24h", "72H": "Last 72h"},
        "filter_map": {
            "ALL": "All",
            "WATCHLIST": "My Portfolio & Watchlist",
            "EQUITIES": "Equities",
            "TRADE": "Trade Wars & Geopolitics",
            "MACRO": "Macro & Central Banks",
            "COMMODITIES": "Commodities",
            "MARKET": "Market"
        }
    }
}
_ = t.get(current_lang, t["CZ"])

st.title(_["title"])
st.caption(_["desc"])

# --- DATA HELPERS ---
def load_app_data():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"portfolio": [], "watchlist": [], "settings": {}}

def load_archive():
    if os.path.exists(ARCHIVE_FILE):
        try:
            with open(ARCHIVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
    return []

def save_archive(archive_list, commit_msg="AI Radar: Aktualizace archivu"):
    with open(ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(archive_list, f, indent=4, ensure_ascii=False)
    try:
        if "GITHUB_TOKEN" in st.secrets:
            token = st.secrets["GITHUB_TOKEN"]
            owner = st.secrets["GITHUB_OWNER"]
            repo = st.secrets["GITHUB_REPO"]
            remote_url = f"https://{owner}:{token}@github.com/{owner}/{repo}.git"
            subprocess.run(["git", "config", "--global", "user.email", "bot@pokornyterminal.cz"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "config", "--global", "user.name", "Terminal Bot"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "pull", "--rebase", remote_url, "main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "add", ARCHIVE_FILE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "commit", "-m", commit_msg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "push", remote_url, "HEAD:main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

app_data = load_app_data()
saved_settings = app_data.get("settings", {})
portfolio_tickers = [str(x).upper().strip() for x in app_data.get("portfolio", []) if str(x).strip()]
watchlist_tickers = [str(x).upper().strip() for x in app_data.get("watchlist", []) if str(x).strip()]
portfolio_set = set(portfolio_tickers)
watchlist_set = set(watchlist_tickers)
tickers = sorted(list(portfolio_set | watchlist_set))

api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

if not api_key or not selected_model:
    st.warning(_["err_api"])
    st.stop()

# --- SESSION STATE ---
for key, default in [
    ("live_selected_item", None),
    ("live_analyzed_cache", {}),
    ("live_quick_scores", {}),
    ("live_card_lang_override", {}),
    ("live_excluded_sentiment", set()),
    ("live_chat_history", {}),
    ("live_hidden_ids", set()),
    ("live_custom_block", ""),
    ("live_visible_count", 50),
    ("lab_current_report", None),
    ("lab_chat", []),
    ("lab_saved_id", None),
    ("lib_selected_id", None),
    ("lib_chat", [])
]:
    if key not in st.session_state:
        st.session_state[key] = default

# --- GROQ / OPENAI DYNAMIC API ---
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

def strip_code_fences(raw_text):
    txt = (raw_text or "").strip()
    txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*```$", "", txt)
    return txt.strip()

def escape_control_chars_in_strings(txt):
    out = []
    in_str = False
    escape = False
    for ch in txt:
        if escape:
            out.append(ch)
            escape = False
            continue
        if ch == "\\":
            out.append(ch)
            escape = True
            continue
        if ch == '"':
            in_str = not in_str
            out.append(ch)
            continue
        if in_str and ch in ("\n", "\r", "\t"):
            out.append("\\n" if ch == "\n" else ("\\r" if ch == "\r" else "\\t"))
            continue
        out.append(ch)
    return "".join(out)

def parse_llm_json(raw_text):
    cleaned = strip_code_fences(raw_text)
    start_idx = cleaned.find("{")
    if start_idx != -1:
        cleaned = cleaned[start_idx:]

    decoder = json.JSONDecoder()
    candidates = [cleaned, escape_control_chars_in_strings(cleaned)]

    for cand in candidates:
        try:
            obj, _ = decoder.raw_decode(cand)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass

    for cand in candidates:
        for suffix in ['"', '"}', '"\n}', '"}}']:
            try:
                obj, _ = decoder.raw_decode(cand + suffix)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                continue

    fallback = {}
    str_keys = (
        "titulek", "hlavni_nadpis", "preklad_shrnuti", "kategorie", "rezim",
        "hlavni_ticker", "hlavni_obraz", "makro_fed", "akcie_sektory",
        "geopolitika_komodity", "dopad_portfolio", "co_se_stalo",
        "proc_to_hybe_trhem", "na_co_se_zamerit"
    )
    for key in str_keys:
        m = re.search(rf'"{key}"\s*:\s*"([^"]*)', cleaned)
        if m:
            fallback[key] = m.group(1)
    for key in ("sentiment_score", "sentiment_skore"):
        m = re.search(rf'"{key}"\s*:\s*([+-]?\d+(?:\.\d+)?)', cleaned)
        if m:
            try:
                fallback[key] = float(m.group(1))
            except Exception:
                pass
    if fallback:
        return fallback

    raise ValueError(f"Neplatný JSON z AI enginu: {cleaned[:260]}")

def call_llm_api(messages, api_klic, provider, model_name, temperature=0.15, timeout=35, max_tokens=1600, json_mode=False):
    url = "https://api.groq.com/openai/v1/chat/completions" if provider == "Groq" else "https://api.openai.com/v1/chat/completions"
    models_to_try = [model_name]
    if provider == "Groq":
        for m in get_groq_available_models(api_klic):
            if m not in models_to_try:
                models_to_try.append(m)

    last_err = ""
    for mdl in models_to_try:
        payload_dict = {
            "model": mdl,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        if json_mode:
            payload_dict["response_format"] = {"type": "json_object"}
        payload = json.dumps(payload_dict).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": f"Bearer {api_klic}",
                "Content-Type": "application/json",
                "User-Agent": random.choice(USER_AGENTS)
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")[:250]
            last_err = f"HTTP {e.code}: {err_body}"
            if json_mode and e.code in (400, 422):
                payload_dict.pop("response_format", None)
                try:
                    req2 = urllib.request.Request(
                        url,
                        data=json.dumps(payload_dict).encode("utf-8"),
                        headers={
                            "Authorization": f"Bearer {api_klic}",
                            "Content-Type": "application/json",
                            "User-Agent": random.choice(USER_AGENTS)
                        },
                        method="POST"
                    )
                    with urllib.request.urlopen(req2, timeout=timeout) as resp2:
                        data2 = json.loads(resp2.read().decode("utf-8"))
                        return data2["choices"][0]["message"]["content"]
                except Exception:
                    pass
            if e.code in (400, 404, 413, 429) and mdl != models_to_try[-1]:
                continue
            raise RuntimeError(last_err)
    raise RuntimeError(last_err)

# --- LIVE MARKET TAPE (MACRO SNAPSHOT FOR BRIEF) ---
@st.cache_data(ttl=300, show_spinner=False)
def fetch_live_market_tape():
    tape_specs = [
        ("S&P 500", "SPY", "price"),
        ("Nasdaq", "QQQ", "price"),
        ("VIX", "^VIX", "num"),
        ("US 10Y", "^TNX", "yield"),
        ("Gold", "GC=F", "price"),
        ("WTI Oil", "CL=F", "price"),
        ("DXY", "DX-Y.NYB", "num")
    ]
    syms = [s[1] for s in tape_specs]
    out = []
    try:
        df = yf.download(syms, period="5d", interval="1d", group_by="ticker", progress=False, threads=True)
        if df is None or df.empty:
            return []
        for lbl, sym, fmt in tape_specs:
            try:
                sub = df[sym] if isinstance(df.columns, pd.MultiIndex) and sym in df.columns.get_level_values(0) else df
                closes = sub["Close"].dropna()
                if len(closes) < 2:
                    continue
                last_v = float(closes.iloc[-1])
                prev_v = float(closes.iloc[-2])
                if prev_v <= 0:
                    continue
                chg_pct = ((last_v / prev_v) - 1.0) * 100.0
                if fmt == "yield":
                    val_str = f"{last_v:.2f}%"
                elif fmt == "price":
                    val_str = f"${last_v:,.2f}"
                else:
                    val_str = f"{last_v:.2f}"
                out.append({"label": lbl, "symbol": sym, "val_str": val_str, "chg_pct": round(chg_pct, 2)})
            except Exception:
                continue
    except Exception:
        pass
    return out

# --- MULTI-SOURCE REAL-TIME NEWS ENGINE ---
WIRE_FEEDS = [
    ("CNBC Top News", "https://www.cnbc.com/id/100003114/device/rss/rss.html", "MARKET"),
    ("CNBC World Markets", "https://www.cnbc.com/id/15837362/device/rss/rss.html", "MARKET"),
    ("CNBC Finance", "https://www.cnbc.com/id/10000664/device/rss/rss.html", "EQUITIES"),
    ("CNBC Economy", "https://www.cnbc.com/id/20910258/device/rss/rss.html", "MACRO"),
    ("CNBC Earnings", "https://www.cnbc.com/id/15839135/device/rss/rss.html", "EQUITIES"),
    ("CNBC Investing", "https://www.cnbc.com/id/15839069/device/rss/rss.html", "MARKET"),
    ("CNBC Tech", "https://www.cnbc.com/id/19854910/device/rss/rss.html", "EQUITIES"),
    ("CNBC World", "https://www.cnbc.com/id/100727362/device/rss/rss.html", "TRADE"),
    ("CNBC Energy", "https://www.cnbc.com/id/19836768/device/rss/rss.html", "COMMODITIES"),
    ("WSJ Markets", "https://feeds.a.dj.com/rss/RSSMarketsMain.xml", "MARKET"),
    ("WSJ Business", "https://feeds.a.dj.com/rss/WSJcomUSBusiness.xml", "EQUITIES"),
    ("MarketWatch", "https://feeds.marketwatch.com/marketwatch/topstories/", "MARKET"),
    ("MarketWatch Bulletins", "https://feeds.marketwatch.com/marketwatch/realtimeheadlines/", "MARKET"),
    ("Seeking Alpha", "https://seekingalpha.com/market_currents.xml", "EQUITIES"),
    ("Investing.com Stocks", "https://www.investing.com/rss/news_25.rss", "EQUITIES"),
    ("Investing.com Economy", "https://www.investing.com/rss/news_14.rss", "MACRO"),
    ("Investing.com Commodities", "https://www.investing.com/rss/news_11.rss", "COMMODITIES"),
    ("Yahoo Finance", "https://finance.yahoo.com/news/rssindex", "MARKET"),
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml", "MACRO"),
    ("Reuters / Bloomberg Wire", "https://news.google.com/rss/search?q=(site:reuters.com+OR+site:bloomberg.com)+(stocks+OR+Fed+OR+tariffs+OR+oil+OR+gold)+when:2d&hl=en-US&gl=US&ceid=US:en", "MARKET"),
    ("Google News Markets", "https://news.google.com/rss/search?q=(stocks+OR+S%26P+500+OR+Nasdaq+OR+Wall+Street)+when:3d&hl=en-US&gl=US&ceid=US:en", "MARKET"),
    ("Google News Macro", "https://news.google.com/rss/search?q=(Fed+OR+inflation+OR+CPI+OR+interest+rates+OR+treasury)+when:3d&hl=en-US&gl=US&ceid=US:en", "MACRO"),
    ("Google News Equities", "https://news.google.com/rss/search?q=(earnings+OR+guidance+OR+Nvidia+OR+Apple+OR+Amazon)+when:3d&hl=en-US&gl=US&ceid=US:en", "EQUITIES")
]

BLOCKED_URL_SECTIONS = (
    "/make-it/", "/personal-finance/", "/select/", "/lifestyle/", "/sports/",
    "/entertainment/", "/travel/", "/real-estate-advice/", "/retirement/",
    "/family/", "/health-wellness/", "/horoscopes/"
)

DEFAULT_NOISE_PATTERNS = (
    "3 stocks to", "2 stocks to", "5 stocks to", "motley fool", "investorplace",
    "401(k)", "roth ira", "social security check", "i'm in my", "i am in my",
    "should i ", "am i a ", "my son", "my daughter", "my husband", "my wife", "my brother",
    "my sister", "my mom", "my dad", "my parents", "my family", "dying mother", "dying father",
    "in hospital", "inheritance", "estate planning", "divorce", "wedding", "credit card",
    "student loan", "mortgage rate for", "is it time to buy", "24/7 wall st", "buyer beware",
    "i hate that", "the moneyist", "retire at", "retirement savings", "gotrade", "side hustle",
    "passive income", "lottery", "powerball", "mega millions", "celebrity", "kardashian",
    "taylor swift", "nfl", "nba", "world cup", "olympics", "recipe", "weight loss"
)

MARKET_SIGNAL_REGEX = re.compile(
    r"\b("
    r"stock|stocks|shares|equity|equities|market|markets|wall street|s&p|nasdaq|dow|russell|"
    r"nyse|ipo|etf|index|indices|rally|selloff|sell-off|correction|bull|bear|volatility|vix|"
    r"investor|investors|hedge fund|institutional|short seller|short interest|valuation|multiple|"
    r"earnings|revenue|profit|loss|eps|guidance|forecast|outlook|quarter|q1|q2|q3|q4|fiscal|"
    r"margin|margins|cash flow|fcf|capex|dividend|buyback|repurchase|merger|acquisition|m&a|"
    r"takeover|antitrust|sec|lawsuit|fda|approval|trial|contract|backlog|layoff|layoffs|ceo|cfo|"
    r"upgrade|downgrade|price target|analyst|wall st|sec filing|13f|insider|"
    r"fed|federal reserve|powell|fomc|central bank|ecb|boj|boe|pboc|interest rate|rate cut|rate hike|"
    r"inflation|cpi|ppi|pce|gdp|recession|unemployment|payrolls|nonfarm|jobless|jobs report|"
    r"treasury|treasuries|bond|bonds|yield|yields|10-year|2-year|credit|debt|deficit|stimulus|"
    r"tariff|tariffs|trade war|sanction|sanctions|export control|embargo|opec|geopolit|"
    r"china|taiwan|iran|russia|ukraine|israel|middle east|white house|congress|senate|pentagon|"
    r"oil|crude|wti|brent|gold|silver|copper|lithium|uranium|natural gas|lng|commodity|commodities|"
    r"dollar|dxy|euro|yen|yuan|currency|forex|fx|bitcoin|crypto|ethereum|"
    r"ai|artificial intelligence|semiconductor|semiconductors|chip|chips|gpu|data center|cloud|"
    r"nvidia|apple|microsoft|alphabet|google|amazon|meta|tesla|broadcom|amd|intel|tsmc|asml|"
    r"palantir|oracle|salesforce|netflix|berkshire|jpmorgan|goldman|morgan stanley|boeing|"
    r"eli lilly|novo nordisk|exxon|chevron|applovin"
    r")\b",
    re.IGNORECASE
)

COMMON_NON_TICKER_WORDS = {
    "ALL", "AND", "FOR", "THE", "ARE", "BUT", "NOT", "YOU", "CAN", "NEW", "NOW",
    "OUT", "WHY", "HOW", "WHO", "HAS", "HAD", "WAS", "ITS", "OUR", "TOP", "BIG",
    "LOW", "HIGH", "BUY", "SELL", "HOLD", "FED", "SEC", "GDP", "CPI", "PPI", "OIL",
    "GOLD", "USD", "EUR", "CZK", "ETF", "IPO", "CEO", "CFO", "USA", "WAR", "TAX"
}

CZ_DAYS = {0: "po", 1: "út", 2: "st", 3: "čt", 4: "pá", 5: "so", 6: "ne"}
EN_DAYS = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"}

def format_timestamp(dt_utc, lang="CZ"):
    dt_prg = dt_utc.astimezone(ZoneInfo("Europe/Prague"))
    if lang == "EN":
        day_abbr = EN_DAYS.get(dt_prg.weekday(), "")
        return f"{day_abbr} {dt_prg.strftime('%Y-%m-%d %H:%M')} CET"
    day_abbr = CZ_DAYS.get(dt_prg.weekday(), "")
    return f"{day_abbr} {dt_prg.day}. {dt_prg.month}. {dt_prg.year} {dt_prg.strftime('%H:%M')} SEČ"

def format_age_short(ts_unix):
    diff_min = max(0, int((datetime.now(ZoneInfo("UTC")).timestamp() - ts_unix) // 60))
    if diff_min < 60:
        return f"{diff_min}m"
    diff_h = diff_min // 60
    if diff_h < 24:
        return f"{diff_h}h"
    return f"{diff_h // 24}d"

def clean_html_text(raw_html):
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()

def is_market_relevant_article(title, summary, link, matched_ticker=None):
    link_low = (link or "").lower()
    if any(sec in link_low for sec in BLOCKED_URL_SECTIONS):
        return False

    combined_low = f"{title} {summary}".lower()
    if any(noise in combined_low for noise in DEFAULT_NOISE_PATTERNS):
        return False

    if matched_ticker:
        return True

    if MARKET_SIGNAL_REGEX.search(title):
        return True
    if summary and MARKET_SIGNAL_REGEX.search(summary[:280]):
        return True

    return False

def classify_topic_key(title_lower, default_key):
    if any(k in title_lower for k in ("tariff", "trade war", "sanction", "china", "export control", "ustr", "customs", "geopolit", "iran", "russia", "ukraine", "israel")):
        return "TRADE"
    if any(k in title_lower for k in ("fed ", "federal reserve", "powell", "fomc", "cpi", "inflation", "pce", "payroll", "unemployment", "gdp", "treasury", "yield", "interest rate", "ecb")):
        return "MACRO"
    if any(k in title_lower for k in ("oil", "crude", "wti", "brent", "gold", "xau", "copper", "natural gas", "opec", "commodity")):
        return "COMMODITIES"
    if any(k in title_lower for k in ("earnings", "revenue", "eps", "guidance", "quarter", "q1", "q2", "q3", "q4", "shares", "stock", "ceo", "merger", "buyback", "ai ", "nvidia", "apple", "dell", "amazon", "google", "microsoft", "meta", "tesla", "applovin")):
        return "EQUITIES"
    return default_key

def parse_single_rss(source_name, url, default_key, matched_ticker=None, max_items=50):
    items_out = []
    try:
        resp = requests.get(url, headers=get_headers(is_html=False), timeout=10)
        if resp.status_code != 200 or not resp.content:
            return []
        root = ET.fromstring(resp.content)
        for item in root.findall(".//item")[:max_items]:
            title = (item.find("title").text or "").strip() if item.find("title") is not None else ""
            if not title:
                continue
            link = (item.find("link").text or "#").strip() if item.find("link") is not None else "#"
            desc_raw = (item.find("description").text or "") if item.find("description") is not None else ""
            summary = clean_html_text(desc_raw)

            if not is_market_relevant_article(title, summary, link, matched_ticker):
                continue

            pub_raw = (item.find("pubDate").text or "").strip() if item.find("pubDate") is not None else ""
            try:
                dt_parsed = pd.to_datetime(pub_raw, utc=True).to_pydatetime()
            except Exception:
                dt_parsed = datetime.now(ZoneInfo("UTC"))

            ts_unix = dt_parsed.timestamp()
            uid = hashlib.md5(f"{title[:70]}_{int(ts_unix // 3600)}".encode("utf-8")).hexdigest()[:12]
            topic_key = classify_topic_key(title.lower(), default_key)

            items_out.append({
                "id": uid,
                "title": title,
                "summary": summary,
                "link": link,
                "source": source_name,
                "topic_key": topic_key,
                "ticker": matched_ticker,
                "pub_utc_iso": dt_parsed.isoformat(),
                "pub_cz": format_timestamp(dt_parsed, "CZ"),
                "pub_en": format_timestamp(dt_parsed, "EN"),
                "_ts": ts_unix
            })
    except Exception:
        pass
    return items_out

def deduplicate_news_items(raw_all):
    raw_all.sort(key=lambda x: x["_ts"], reverse=True)
    deduped = []
    for cand in raw_all:
        c_low = cand["title"].lower()
        is_dup = False
        for ex_item in deduped:
            sim = SequenceMatcher(None, c_low[:75], ex_item["title"].lower()[:75]).ratio()
            if sim > 0.80:
                is_dup = True
                if "news.google.com" in ex_item["link"] and "news.google.com" not in cand["link"]:
                    ex_item["link"] = cand["link"]
                    ex_item["source"] = cand["source"]
                    if len(cand["summary"]) > len(ex_item["summary"]):
                        ex_item["summary"] = cand["summary"]
                if cand["ticker"] and not ex_item["ticker"]:
                    ex_item["ticker"] = cand["ticker"]
                break
        if not is_dup:
            deduped.append(cand)
    return deduped

def tag_user_tickers(items, user_tickers):
    if not user_tickers:
        return items
    valid_tkrs = sorted([tk for tk in user_tickers if len(tk) >= 2], key=len, reverse=True)
    if not valid_tkrs:
        return items
    rx = re.compile(r"\b(" + "|".join(re.escape(tk) for tk in valid_tkrs) + r")\b")
    for it in items:
        if not it.get("ticker"):
            m = rx.search(f"{it['title']} {it['summary']}".upper())
            if m:
                it["ticker"] = m.group(1)
    return items

@st.cache_data(ttl=3600, show_spinner=False)
def resolve_ticker_company_name(sym):
    try:
        info = yf.Ticker(sym).fast_info
        if getattr(info, "last_price", None) is None and getattr(info, "previous_close", None) is None:
            return None
        full_info = yf.Ticker(sym).info
        short_name = (full_info.get("shortName") or full_info.get("longName") or "").strip()
        if short_name:
            clean_name = re.sub(r",?\s*(Inc\.?|Corp\.?|Corporation|Ltd\.?|Limited|PLC|S\.A\.|N\.V\.|Holdings|Class [A-Z])$", "", short_name, flags=re.IGNORECASE).strip()
            return clean_name or short_name
        return sym
    except Exception:
        return None

@st.cache_data(ttl=300, show_spinner=False)
def fetch_ticker_specific_news(sym, company_name=None):
    tasks = [
        (f"Yahoo ({sym})", f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={sym}®ion=US&lang=en-US", "EQUITIES", sym)
    ]
    if company_name and company_name.upper() != sym.upper():
        q_gn = requests.utils.quote(f'("{company_name}" OR "{sym} stock") when:7d')
    else:
        q_gn = requests.utils.quote(f'"{sym}" (stock OR shares OR earnings) when:7d')
    tasks.append((f"News ({sym})", f"https://news.google.com/rss/search?q={q_gn}&hl=en-US&gl=US&ceid=US:en", "EQUITIES", sym))

    raw_tkr = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = [ex.submit(parse_single_rss, s, u, tg, tk, 50) for (s, u, tg, tk) in tasks]
        for fut in as_completed(futures):
            raw_tkr.extend(fut.result())

    return deduplicate_news_items(raw_tkr)[:100]

@st.cache_data(ttl=300, show_spinner=False)
def fetch_live_wire_feed(user_tickers_tuple):
    tasks = []
    for src_name, url, tkey in WIRE_FEEDS:
        tasks.append((src_name, url, tkey, None))

    user_list = list(user_tickers_tuple)
    for tkr in user_list:
        yf_url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={tkr}®ion=US&lang=en-US"
        tasks.append((f"Watchlist ({tkr})", yf_url, "EQUITIES", tkr))

    for i in range(0, min(len(user_list), 24), 8):
        chunk = user_list[i:i + 8]
        q_wl = requests.utils.quote("(" + " OR ".join(f'"{tk}"' for tk in chunk) + ") (stock OR shares OR earnings) when:7d")
        tasks.append(("Watchlist Wire", f"https://news.google.com/rss/search?q={q_wl}&hl=en-US&gl=US&ceid=US:en", "EQUITIES", None))

    raw_all = []
    with ThreadPoolExecutor(max_workers=16) as ex:
        futures = [ex.submit(parse_single_rss, s, u, tg, tk, 50) for (s, u, tg, tk) in tasks]
        for fut in as_completed(futures):
            raw_all.extend(fut.result())

    deduped = deduplicate_news_items(raw_all)[:650]
    return tag_user_tickers(deduped, user_list)

@st.cache_data(ttl=1800, show_spinner=False)
def scrape_article_body(url, fallback_summary):
    if not url or url == "#" or "news.google.com" in url:
        return fallback_summary
    try:
        resp = requests.get(url, headers=get_headers(is_html=True), timeout=7)
        if resp.status_code != 200:
            return fallback_summary
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
        clean_paras = [p for p in paragraphs if len(p) > 45 and "cookie" not in p.lower() and "subscribe" not in p.lower()]
        full_txt = " ".join(clean_paras)
        if len(full_txt) > 220:
            return full_txt[:3800]
    except Exception:
        pass
    return fallback_summary

# --- BATCH AI SENTIMENT SCANNER (1-CLICK TOP 25) ---
def batch_scan_headlines(items_slice, api_klic, provider, model_name):
    lines = "\n".join([f"- ID:{it['id']} | {it['title']}" for it in items_slice])
    prompt = f"""You are a quantitative S&P 500 sentiment engine.
Score each headline below for its real market impact on the S&P 500 (-0.8000 to +0.8000) and impact level (HIGH, MED, LOW).
Return ONLY valid JSON:
{{"items": [{{"id": "...", "score": 0.0450, "impact": "MED"}}]}}

Headlines:
{lines}"""
    try:
        raw_out = call_llm_api(
            [{"role": "user", "content": prompt}],
            api_klic, provider, model_name,
            temperature=0.05, timeout=40, max_tokens=2200, json_mode=True
        )
        parsed = parse_llm_json(raw_out)
        res_map = {}
        for row in parsed.get("items", []):
            rid = str(row.get("id", "")).strip()
            if not rid:
                continue
            try:
                sc = float(row.get("score", 0.0))
            except Exception:
                sc = 0.0
            imp = str(row.get("impact", "LOW")).upper().strip()
            if imp not in ("HIGH", "MED", "LOW"):
                imp = "LOW"
            res_map[rid] = {"score": sc, "impact": imp}
        return res_map, None
    except Exception as e:
        return {}, str(e)

# --- 1-MINUTE MARKET REACTION ENGINE (T0 vs T0 + 30 MIN) ---
@st.cache_data(ttl=300, show_spinner=False)
def get_30min_market_reaction(pub_utc_iso, primary_ticker=None, lang="CZ"):
    pending_msg = t.get(lang, t["CZ"])["react_pending"]
    try:
        pub_utc = datetime.fromisoformat(pub_utc_iso)
        now_utc = datetime.now(ZoneInfo("UTC"))
        elapsed_min = (now_utc - pub_utc).total_seconds() / 60.0

        if elapsed_min < 30:
            return pending_msg

        ny_tz = ZoneInfo("America/New_York")
        t0_ny = pub_utc.astimezone(ny_tz)
        t30_ny = t0_ny + timedelta(minutes=30)

        def calc_ticker_move(sym):
            df_1m = yf.download(sym, period="5d", interval="1m", prepost=True, progress=False)
            if df_1m is None or df_1m.empty:
                return None
            if isinstance(df_1m.columns, pd.MultiIndex):
                df_1m.columns = df_1m.columns.get_level_values(0)
            idx = df_1m.index
            if idx.tz is None:
                idx = idx.tz_localize("UTC").tz_convert(ny_tz)
            else:
                idx = idx.tz_convert(ny_tz)
            df_1m.index = idx

            after_t0 = df_1m[df_1m.index >= t0_ny]
            after_t30 = df_1m[df_1m.index >= t30_ny]
            if after_t0.empty or after_t30.empty:
                return None
            if (after_t0.index[0] - t0_ny).total_seconds() > 900:
                return None
            p0 = float(after_t0["Open"].iloc[0])
            p30 = float(after_t30["Close"].iloc[0])
            if p0 <= 0:
                return None
            return ((p30 / p0) - 1.0) * 100.0

        spy_chg = calc_ticker_move("SPY")
        tkr_chg = calc_ticker_move(primary_ticker) if (primary_ticker and primary_ticker != "SPY") else None

        parts = []
        suffix = "za 30 min" if lang == "CZ" else "in 30 min"
        if spy_chg is not None:
            parts.append(f"S&P 500 (SPY): {spy_chg:+.2f} % {suffix}")
        if tkr_chg is not None:
            parts.append(f"{primary_ticker}: {tkr_chg:+.2f} % {suffix}")

        if parts:
            return " | ".join(parts) + "."
        return "Zpráva vyšla mimo aktivní obchodní hodiny US burzy (víkend / noční pauza)." if lang == "CZ" else "Published outside active US market hours (weekend / overnight)."
    except Exception:
        return pending_msg

# --- AI NEWS CARD ANALYZER ---
def analyze_single_news(item, full_text, api_klic, provider, model_name, lang):
    if lang == "CZ":
        lang_instr = "Piš 100% čistou, spisovnou češtinou bez anglických frází."
        cat_opts = '"Firmy" nebo "Obchodní války" nebo "Makro" nebo "Centrální banky" nebo "Komodity" nebo "Geopolitika"'
    else:
        lang_instr = "Write 100% pure, concise, institutional English. Do NOT use Czech words."
        cat_opts = '"Equities" or "Trade Wars" or "Macro" or "Central Banks" or "Commodities" or "Geopolitics"'

    prompt = f"""You are a senior quantitative & macro market analyst.
Analyze the news article below and evaluate its real impact on the S&P 500 index (Risk-On vs. Risk-Off).
{lang_instr}

SCORING RULES (`sentiment_score`):
- Range from -1.0000 to +1.0000 (4 decimal places).
- Single company (earnings, orders, guidance): typically -0.1000 to +0.1000 (e.g. +0.0450).
- Sector / megacap news: -0.2500 to +0.2500.
- Macro / Fed / Inflation / Tariffs / Trade Wars / Geopolitics: -0.8000 to +0.8000 (e.g. broad tariffs = -0.4400).

STRICT RULES:
- Return ONLY valid JSON with no extra text. Avoid unescaped double quotes inside string values.
- `titulek`: Headline in target language.
- `preklad_shrnuti`: Concise summary of the article in target language with all hard numbers.
- `co_se_stalo`: 3-4 factual sentences on what happened in target language.
- `proc_to_hybe_trhem`: 2-3 sentences on why and how it moves the S&P 500 in target language.

Original headline: {item['title']}
Source: {item['source']}
Article text:
{(full_text or item['summary'])[:2800]}

JSON structure:
{{
    "titulek": "...",
    "preklad_shrnuti": "...",
    "kategorie": {cat_opts},
    "sentiment_score": 0.0450,
    "hlavni_ticker": "DELL" or "",
    "co_se_stalo": "...",
    "proc_to_hybe_trhem": "..."
}}"""
    try:
        raw_out = call_llm_api(
            [{"role": "user", "content": prompt}],
            api_klic, provider, model_name,
            temperature=0.1, timeout=35, max_tokens=2000, json_mode=True
        )
        return parse_llm_json(raw_out)
    except Exception as e:
        return {"error": str(e)}

def get_or_create_card(raw_item, target_lang):
    cache_key = f"{raw_item['id']}_{target_lang}"
    if cache_key in st.session_state.live_analyzed_cache:
        card_obj = st.session_state.live_analyzed_cache[cache_key]
        pending_txt = t.get(target_lang, t["CZ"])["react_pending"]
        if card_obj.get("reakce_trhu") == pending_txt:
            card_obj["reakce_trhu"] = get_30min_market_reaction(card_obj["pub_utc_iso"], card_obj.get("hlavni_ticker"), target_lang)
            st.session_state.live_analyzed_cache[cache_key] = card_obj
        return card_obj, None

    full_body = scrape_article_body(raw_item["link"], raw_item["summary"])
    ai_res = analyze_single_news(raw_item, full_body, api_key, model_provider, selected_model, target_lang)
    if "error" in ai_res:
        return None, ai_res["error"]

    det_tkr = (ai_res.get("hlavni_ticker") or raw_item.get("ticker") or "").strip().upper()
    react_txt = get_30min_market_reaction(raw_item["pub_utc_iso"], det_tkr, target_lang)
    now_dt = datetime.now(ZoneInfo("Europe/Prague"))
    t_loc = t.get(target_lang, t["CZ"])
    pub_disp = raw_item.get("pub_en" if target_lang == "EN" else "pub_cz", raw_item.get("pub_cz", ""))
    raw_score = ai_res.get("sentiment_score", ai_res.get("sentiment_skore", 0.0))
    try:
        score_val = float(raw_score)
    except Exception:
        score_val = 0.0

    card_data = {
        "id": f"{now_dt.strftime('%Y%m%d_%H%M%S')}_NEWS_{raw_item['id']}_{target_lang}",
        "raw_id": raw_item["id"],
        "lang": target_lang,
        "datum": pub_disp,
        "pub_disp": pub_disp,
        "pub_utc_iso": raw_item["pub_utc_iso"],
        "typ": t_loc["lib_card_lbl"],
        "tema": det_tkr if det_tkr else ai_res.get("kategorie", t_loc["filter_map"]["MARKET"]),
        "source": raw_item["source"],
        "link": raw_item["link"],
        "title": raw_item["title"],
        "summary": raw_item["summary"],
        "full_text": full_body,
        "hlavni_nadpis": ai_res.get("titulek") or raw_item["title"],
        "titulek_cz": ai_res.get("titulek") or raw_item["title"],
        "preklad_shrnuti": ai_res.get("preklad_shrnuti") or raw_item["summary"],
        "kategorie": ai_res.get("kategorie") or t_loc["filter_map"].get(raw_item["topic_key"], t_loc["filter_map"]["MARKET"]),
        "hlavni_ticker": det_tkr,
        "sentiment_score": score_val,
        "sentiment_skore": score_val,
        "rezim": "RISK-ON" if score_val > 0.005 else ("RISK-OFF" if score_val < -0.005 else "NEUTRAL"),
        "co_se_stalo": ai_res.get("co_se_stalo", ""),
        "proc_to_hybe_trhem": ai_res.get("proc_to_hybe_trhem", ""),
        "reakce_trhu": react_txt
    }
    st.session_state.live_analyzed_cache[cache_key] = card_data
    return card_data, None

def render_news_card(card_obj):
    card_lang = card_obj.get("lang", current_lang)
    t_loc = t.get(card_lang, t["CZ"])

    score = float(card_obj.get("sentiment_score", 0.0))
    if score > 0.005:
        sc_bg, sc_fg = "rgba(34,197,94,0.16)", "#22C55E"
    elif score < -0.005:
        sc_bg, sc_fg = "rgba(239,68,68,0.16)", "#EF4444"
    else:
        sc_bg, sc_fg = "rgba(161,161,170,0.16)", "#A1A1AA"

    cat_lbl = card_obj.get("kategorie", t_loc["filter_map"]["MARKET"])
    tkr_lbl = card_obj.get("hlavni_ticker", "")
    cat_full = f"{cat_lbl} · {tkr_lbl}" if tkr_lbl else cat_lbl
    pub_show = card_obj.get("pub_disp", card_obj.get("pub_cz", card_obj.get("datum", "")))

    html = (
        f'<div class="news-card">'
        f'<div class="news-time">{pub_show}  ·  {card_obj.get("source", "")}</div>'
        f'<div class="news-title">{card_obj.get("hlavni_nadpis", card_obj.get("titulek_cz", card_obj.get("title", "")))}</div>'
        f'<div class="news-sub">{t_loc["card_sub"]}  ·  <a href="{card_obj.get("link", "#")}" target="_blank" style="color:#60A5FA; text-decoration:none;">{t_loc["card_src_link"]}</a></div>'
        f'<p class="news-body">{card_obj.get("preklad_shrnuti", "")}</p>'
        f'<div class="news-pill-row">'
        f'<span class="news-cat-pill">{cat_full}</span>'
        f'<span class="news-score-pill" style="background:{sc_bg}; color:{sc_fg};">{score:+.4f}</span>'
        f'</div>'
        f'<div class="news-caption">{t_loc["score_desc"]}</div>'
        f'<div class="news-ai-box">'
        f'<div class="news-ai-hdr">✦ {t_loc["ai_expl_hdr"]} <span class="news-ai-tag">AI</span></div>'
        f'<div class="news-sec-lbl">{t_loc["what_happened"]}</div>'
        f'<p class="news-sec-txt">{card_obj.get("co_se_stalo", "")}</p>'
        f'<div class="news-sec-lbl">{t_loc["why_sp500"]}</div>'
        f'<p class="news-sec-txt">{card_obj.get("proc_to_hybe_trhem", "")}</p>'
        f'<div class="news-sec-lbl">{t_loc["how_reacted"]}</div>'
        f'<p class="news-sec-txt" style="color:#A1A1AA;">{card_obj.get("reakce_trhu", t_loc["react_pending"])}</p>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

    with st.expander(t_loc["orig_exp"], expanded=False):
        st.markdown(f"**{card_obj.get('title', '')}**")
        st.write(card_obj.get("full_text") or card_obj.get("summary") or "")

# --- GLOBAL & EQUITY MARKET BRIEF COLLECTOR ---
@st.cache_data(ttl=600, show_spinner=False)
def fetch_brief_news(query_str="", is_ticker=False, user_tickers_tuple=()):
    collected = []

    if is_ticker and query_str:
        sym = query_str.strip().upper()
        comp_name = resolve_ticker_company_name(sym)
        tkr_items = fetch_ticker_specific_news(sym, comp_name)
        for it in tkr_items:
            collected.append({
                "title": it["title"],
                "summary": it.get("summary", "")[:180],
                "link": it["link"],
                "publisher": it["source"],
                "topic_key": it.get("topic_key", "EQUITIES"),
                "ticker": it.get("ticker") or sym,
                "pub_time_str": it["pub_cz"] if current_lang == "CZ" else it["pub_en"],
                "_ts": it.get("_ts", 0.0)
            })
        wire_all = fetch_live_wire_feed(user_tickers_tuple)
        rx_tkr = re.compile(r"\b" + re.escape(sym) + r"\b", re.IGNORECASE)
        for it in wire_all:
            if (it.get("ticker") or "").upper() == sym or rx_tkr.search(f"{it['title']} {it['summary']}"):
                collected.append({
                    "title": it["title"],
                    "summary": it.get("summary", "")[:180],
                    "link": it["link"],
                    "publisher": it["source"],
                    "topic_key": it.get("topic_key", "EQUITIES"),
                    "ticker": sym,
                    "pub_time_str": it["pub_cz"] if current_lang == "CZ" else it["pub_en"],
                    "_ts": it.get("_ts", 0.0)
                })
        collected.sort(key=lambda x: x.get("_ts", 0.0), reverse=True)
        final_list = []
        for row in collected:
            t_low = row["title"].lower()
            if any(SequenceMatcher(None, t_low[:70], ex["title"].lower()[:70]).ratio() > 0.80 for ex in final_list):
                continue
            row.pop("_ts", None)
            final_list.append(row)
            if len(final_list) >= 18:
                break
        return final_list

    # GLOBÁLNÍ MARKET BRIEF (nebo vlastní téma)
    wire_all = fetch_live_wire_feed(user_tickers_tuple)
    user_set = set(str(x).upper() for x in user_tickers_tuple)

    if query_str and query_str.strip():
        q_low = query_str.strip().lower()
        kw_tuple = tuple(w.strip() for w in re.split(r"[\s,]+", q_low) if len(w.strip()) >= 2)
        for it in wire_all:
            hay = f"{it['title']} {it['summary']}".lower()
            if any(kw in hay for kw in kw_tuple):
                collected.append({
                    "title": it["title"],
                    "summary": it.get("summary", "")[:160],
                    "link": it["link"],
                    "publisher": it["source"],
                    "topic_key": it.get("topic_key", "MARKET"),
                    "ticker": it.get("ticker") or "",
                    "pub_time_str": it["pub_cz"] if current_lang == "CZ" else it["pub_en"],
                    "_ts": it.get("_ts", 0.0)
                })
        if len(collected) < 8:
            try:
                q_encoded = requests.utils.quote(f"{query_str} when:7d")
                url = f"https://news.google.com/rss/search?q={q_encoded}&hl=en-US&gl=US&ceid=US:en"
                resp = requests.get(url, headers=get_headers(), timeout=8)
                if resp.status_code == 200:
                    root = ET.fromstring(resp.content)
                    for item in root.findall(".//item")[:15]:
                        title = item.find("title").text if item.find("title") is not None else _["no_title"]
                        link = item.find("link").text if item.find("link") is not None else "#"
                        pub_raw = item.find("pubDate").text if item.find("pubDate") is not None else ""
                        try:
                            dt_parsed = pd.to_datetime(pub_raw, utc=True)
                            pub_str = dt_parsed.tz_convert("Europe/Prague").strftime("%d. %m. %Y %H:%M")
                            ts = dt_parsed.timestamp()
                        except Exception:
                            pub_str = pub_raw[:22] if len(pub_raw) > 22 else (pub_raw or _["no_time"])
                            ts = 0.0
                        collected.append({
                            "title": title, "summary": "", "link": link, "publisher": "Google News",
                            "topic_key": "MARKET", "ticker": "", "pub_time_str": pub_str, "_ts": ts
                        })
            except Exception:
                pass
        collected.sort(key=lambda x: x.get("_ts", 0.0), reverse=True)
        final_list = []
        for row in collected:
            t_low = row["title"].lower()
            if any(SequenceMatcher(None, t_low[:70], ex["title"].lower()[:70]).ratio() > 0.80 for ex in final_list):
                continue
            row.pop("_ts", None)
            final_list.append(row)
            if len(final_list) >= 20:
                break
        return final_list

    # KOMPLETNÍ STRATIFIKOVANÝ GLOBÁLNÍ MIX (všechny pilíře trhu + portfolio/watchlist)
    buckets = {"MACRO": 7, "MARKET": 7, "EQUITIES": 7, "TRADE": 6, "COMMODITIES": 5}
    counts = {k: 0 for k in buckets}
    wl_count = 0
    wl_limit = 6
    picked = []
    seen_ids = set()

    for it in wire_all:
        if it["id"] in seen_ids:
            continue
        tkey = it.get("topic_key", "MARKET")
        tk_hit = (it.get("ticker") or "").upper()
        take = False
        if tk_hit in user_set and wl_count < wl_limit:
            wl_count += 1
            take = True
        elif tkey in buckets and counts[tkey] < buckets[tkey]:
            counts[tkey] += 1
            take = True

        if take:
            seen_ids.add(it["id"])
            picked.append({
                "title": it["title"],
                "summary": it.get("summary", "")[:150],
                "link": it["link"],
                "publisher": it["source"],
                "topic_key": tkey,
                "ticker": tk_hit,
                "pub_time_str": it["pub_cz"] if current_lang == "CZ" else it["pub_en"],
                "_ts": it.get("_ts", 0.0)
            })
        if len(picked) >= 34:
            break

    picked.sort(key=lambda x: x.get("_ts", 0.0), reverse=True)
    for row in picked:
        row.pop("_ts", None)
    return picked

def generuj_ai_report(tema, typ, zpravy_text, market_tape, api_klic, provider, model_name, lang, ptf_list, wl_list):
    lang_rules = (
        "Piš 100% čistou, přirozenou a spisovnou češtinou na úrovni institucionálního analytika bez anglicismů a bez vaty."
        if lang == "CZ" else "Write 100% pure, concise, institutional English in the style of a Goldman Sachs / Bloomberg morning desk brief."
    )
    tape_str = ", ".join([f"{m['label']}: {m['val_str']} ({m['chg_pct']:+.2f}%)" for m in market_tape]) if market_tape else "N/A"

    if typ == "MARKET BRIEF":
        prompt = f"""Jsi Chief Market Strategist připravující kompletní institucionální Globální Market Brief ({tema}).
{lang_rules}
Syntetizuj níže uvedená živá tržní data a všechny klíčové zprávy napříč ekonomikou, centrálními bankami, akciemi, geopolitikou i komoditami do jednoho uceleného reportu.
Vrať VÝHRADNĚ platný JSON bez neescapovaných uvozovek uvnitř řetězců. Používej pouze fakta a čísla z přiložených dat.

ŽIVÁ TRŽNÍ DATA:
{tape_str}

MOJE PORTFOLIO: {", ".join(ptf_list) if ptf_list else "žádné"}
MŮJ WATCHLIST: {", ".join(wl_list) if wl_list else "žádný"}

ZPRÁVY NAPŘÍČ TRHY:
{zpravy_text}

Struktura JSON:
{{
    "hlavni_nadpis": "Výstižný, silný titulek shrnující hlavní režim a dění na globálních trzích.",
    "rezim": "RISK-ON" nebo "RISK-OFF" nebo "NEUTRAL",
    "sentiment_skore": <desetinné číslo od -1.00 do 1.00>,
    "hlavni_obraz": "3-5 hutných vět shrnujících celkový obraz trhu, náladu investorů a hlavní hybatel dne s konkrétními čísly.",
    "makro_fed": "3-4 věty o centrálních bankách (Fed/ECB), inflaci, sazbách, dluhopisech a makrodatech.",
    "akcie_sektory": "3-4 věty o hlavních indexech, výsledcích firem, AI/technologiích a sektorové rotaci.",
    "geopolitika_komodity": "2-4 věty o clech, obchodních válkách, geopolitice, ropě, zlatu a měnách (USD).",
    "dopad_portfolio": "2-4 věty vyhodnocující přímý nebo sektorový dopad aktuálního dění na tickery z Mého Portfolia a Watchlistu.",
    "na_co_se_zamerit": "3 konkrétní katalyzátory, cenové úrovně nebo makro události ke sledování v nejbližších dnech jako souvislý text."
}}"""
        max_tok = 3000
    else:
        prompt = f"""Jsi seniorní akciový analytik připravující hloubkový zpravodajský přehled pro akcii {tema}.
{lang_rules}
Syntetizuj níže uvedené nejnovější zprávy do jasného, věcného reportu. Vrať VÝHRADNĚ platný JSON bez neescapovaných uvozovek uvnitř řetězců.

ŽIVÝ KONTEXT TRHU:
{tape_str}

ZPRÁVY PRO {tema}:
{zpravy_text}

Struktura JSON:
{{
    "hlavni_nadpis": "Výstižný, věcný titulek shrnující hlavní dění kolem {tema}.",
    "rezim": "RISK-ON" nebo "RISK-OFF" nebo "NEUTRAL",
    "sentiment_skore": <desetinné číslo od -1.00 do 1.00>,
    "co_se_stalo": "Shrnutí hlavních událostí v 4-6 věcných větách s konkrétními čísly.",
    "proc_to_hybe_trhem": "Dopad na valuaci, marže, růst tržeb, konkurenční pozici a sentiment investorů.",
    "na_co_se_zamerit": "2-3 konkrétní faktory, katalyzátory nebo rizika ke sledování jako prostý text."
}}"""
        max_tok = 2200

    try:
        vysledek = call_llm_api(
            [{"role": "user", "content": prompt}],
            api_klic, provider, model_name,
            temperature=0.1, timeout=45, max_tokens=max_tok, json_mode=True
        )
        return parse_llm_json(vysledek)
    except Exception as e:
        return {"error": str(e)}

def chat_s_ai(otazka, context_str, historie, api_klic, provider, model_name, lang):
    jazyk_vyzva = "Odpovídej čistou, přirozenou češtinou bez anglicismů." if lang == "CZ" else "Answer in clean, institutional English."
    messages = [{"role": "system", "content": f"Jsi seniorní tržní analytik. Odpovídej věcně a s konkrétními čísly. Kontext zprávy/reportu: {context_str}. {jazyk_vyzva}"}]
    for msg in historie[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": otazka})
    try:
        return call_llm_api(messages, api_klic, provider, model_name, temperature=0.25, timeout=30, max_tokens=1200)
    except Exception as e:
        return f"AI Error ({e})."

def vykresli_report_kartu(rep):
    if rep.get("typ") in ("ZPRÁVA (AI)", "AI NEWS CARD", "MOODIX KARTA"):
        render_news_card(rep)
        return

    skore = float(rep.get("sentiment_skore", 0.0))
    rezim = rep.get("rezim", "NEUTRAL").upper()
    if rezim == "RISK-ON" or skore > 0.15:
        badge_bg, badge_fg = "rgba(34,197,94,0.14)", "#22C55E"
    elif rezim == "RISK-OFF" or skore < -0.15:
        badge_bg, badge_fg = "rgba(239,68,68,0.14)", "#EF4444"
    else:
        badge_bg, badge_fg = "rgba(161,161,170,0.14)", "#A1A1AA"

    tape_html = ""
    tape_items = rep.get("market_tape") or []
    if tape_items:
        pills = []
        for m in tape_items:
            c_pct = float(m.get("chg_pct", 0.0))
            c_col = "#22C55E" if c_pct > 0 else ("#EF4444" if c_pct < 0 else "#A1A1AA")
            pills.append(
                f'<span class="brief-tape-pill"><b>{m.get("label", "")}</b> {m.get("val_str", "")} '
                f'<span style="color:{c_col};">{c_pct:+.2f}%</span></span>'
            )
        tape_html = f'<div class="brief-tape">{"".join(pills)}</div>'

    sections_html = []
    if rep.get("hlavni_obraz"):
        sections_html.append(f'<div class="brief-sec-label">{_["sec_exec"]}</div><p class="brief-body">{rep["hlavni_obraz"]}</p>')
    if rep.get("makro_fed"):
        sections_html.append(f'<div class="brief-sec-label">{_["sec_macro"]}</div><p class="brief-body">{rep["makro_fed"]}</p>')
    if rep.get("akcie_sektory"):
        sections_html.append(f'<div class="brief-sec-label">{_["sec_eq"]}</div><p class="brief-body">{rep["akcie_sektory"]}</p>')
    if rep.get("geopolitika_komodity"):
        sections_html.append(f'<div class="brief-sec-label">{_["sec_geo"]}</div><p class="brief-body">{rep["geopolitika_komodity"]}</p>')
    if rep.get("dopad_portfolio"):
        sections_html.append(
            f'<div class="brief-sec-label">{_["sec_ptf"]}</div>'
            f'<div class="brief-ptf-box"><p class="brief-body">{rep["dopad_portfolio"]}</p></div>'
        )

    # Zpětná kompatibilita pro akciové reporty a starší archivované reporty
    if not sections_html:
        if rep.get("co_se_stalo"):
            sections_html.append(f'<div class="brief-sec-label">{_["what_happened"]}</div><p class="brief-body">{rep["co_se_stalo"]}</p>')
        if rep.get("proc_to_hybe_trhem"):
            sections_html.append(f'<div class="brief-sec-label">{_["why_move"]}</div><p class="brief-body">{rep["proc_to_hybe_trhem"]}</p>')

    watch_val = rep.get("na_co_se_zamerit", "")
    if isinstance(watch_val, list):
        watch_val = " ".join([str(x) for x in watch_val])
    if watch_val:
        sections_html.append(f'<div class="brief-sec-label">{_["watch_next"]}</div><p class="brief-body">{watch_val}</p>')

    html_card = (
        f'<div class="brief-article">'
        f'<div class="brief-meta">{rep.get("datum", "")}  ·  {rep.get("typ", "")}  ·  {rep.get("tema", "")}</div>'
        f'<h1 class="brief-headline">{rep.get("hlavni_nadpis", "")}</h1>'
        f'<span class="brief-badge" style="background-color:{badge_bg}; color:{badge_fg};">{rezim}   {skore:+.2f}</span>'
        f'{tape_html}'
        f'<hr class="brief-divider" />'
        f'{"".join(sections_html)}'
        f'</div>'
    )
    st.markdown(html_card, unsafe_allow_html=True)

    if rep.get("zdroje"):
        with st.expander(f"{_['sources']} ({len(rep['zdroje'])})"):
            for article in rep["zdroje"]:
                tag = f" `{article.get('topic_key')}`" if article.get("topic_key") else ""
                st.markdown(f"- `{article.get('pub_time_str', '')}`{tag} · [{article.get('title', '')}]({article.get('link', '#')})")

# --- MAIN TABS ---
tab_live, tab_gen, tab_lib = st.tabs([_["tab_live"], _["tab_gen"], _["tab_lib"]])

with tab_live:
    if st.session_state.live_selected_item:
        raw_item = st.session_state.live_selected_item
        item_id = raw_item["id"]
        other_lang = "EN" if current_lang == "CZ" else "CZ"
        active_card_lang = st.session_state.live_card_lang_override.get(item_id, current_lang)

        cb1, cb2 = st.columns([4, 1.5])
        with cb1:
            if st.button(_["back_feed"]):
                st.session_state.live_selected_item = None
                st.rerun()
        with cb2:
            tr_btn_lbl = _["btn_tr_back"] if active_card_lang != current_lang else _["btn_tr_other"]
            if st.button(tr_btn_lbl, use_container_width=True, key=f"tr_toggle_{item_id}"):
                st.session_state.live_card_lang_override[item_id] = current_lang if active_card_lang != current_lang else other_lang
                st.rerun()

        with st.spinner(_["spin_ai"]):
            card_obj, err_msg = get_or_create_card(raw_item, active_card_lang)

        if err_msg:
            st.error(f"{_['err_ai']} {err_msg}")
        elif card_obj:
            render_news_card(card_obj)

            cs1, cs2 = st.columns([2.5, 2.5])
            with cs1:
                is_included = item_id not in st.session_state.live_excluded_sentiment
                new_inc = st.checkbox(_["sent_include"], value=is_included, key=f"inc_sent_{item_id}")
                if new_inc and item_id in st.session_state.live_excluded_sentiment:
                    st.session_state.live_excluded_sentiment.remove(item_id)
                    st.rerun()
                elif not new_inc and item_id not in st.session_state.live_excluded_sentiment:
                    st.session_state.live_excluded_sentiment.add(item_id)
                    st.rerun()
            with cs2:
                if st.button(_["save_card"], key=f"save_news_{item_id}", use_container_width=True):
                    arch = load_archive()
                    if not any(x.get("raw_id") == item_id and x.get("lang") == active_card_lang for x in arch):
                        arch.insert(0, card_obj)
                        save_archive(arch, commit_msg=f"AI Radar: Uložena zpráva ({card_obj['tema']})")
                    st.success(_["saved_ok"])

            st.markdown("---")
            st.markdown(f"**{_['ask_news_h']}**")
            st.caption(_["ask_news_sub"])

            chat_list = st.session_state.live_chat_history.setdefault(item_id, [])
            for m in chat_list:
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])

            if q_news := st.chat_input(_["ask_news_ph"], key=f"chat_news_{item_id}"):
                chat_list.append({"role": "user", "content": q_news})
                with st.chat_message("user"):
                    st.markdown(q_news)
                with st.chat_message("assistant"):
                    with st.spinner(_["spin_chat"]):
                        ctx = json.dumps({
                            "titulek": card_obj["hlavni_nadpis"],
                            "clanek": card_obj["full_text"][:2500],
                            "skore_sp500": card_obj["sentiment_score"],
                            "co_se_stalo": card_obj["co_se_stalo"],
                            "proc_to_hybe": card_obj["proc_to_hybe_trhem"],
                            "reakce_trhu": card_obj["reakce_trhu"],
                            "moje_portfolio": portfolio_tickers
                        }, ensure_ascii=False)
                        ans = chat_s_ai(q_news, ctx, chat_list[:-1], api_key, model_provider, selected_model, active_card_lang)
                        st.markdown(ans)
                if not ans.startswith("AI Error"):
                    chat_list.append({"role": "assistant", "content": ans})
                    st.rerun()
    else:
        fmap = _["filter_map"]
        tmap = _["time_opts"]
        filter_keys = ["ALL", "WATCHLIST", "EQUITIES", "TRADE", "MACRO", "COMMODITIES"]
        time_keys = ["ALL", "6H", "24H", "72H"]

        c_top1, c_top2, c_top3, c_top4, c_top5 = st.columns([1.3, 0.9, 1.9, 1.0, 0.75])
        sel_filter_key = c_top1.selectbox(
            _["filter_lbl"], filter_keys, format_func=lambda k: fmap[k], label_visibility="collapsed"
        )
        sel_time_key = c_top2.selectbox(
            _["time_lbl"], time_keys, format_func=lambda k: tmap[k], label_visibility="collapsed"
        )
        q_raw = c_top3.text_input(_["search_lbl"], placeholder=_["search_ph"], label_visibility="collapsed").strip()
        q_filter = q_raw.lower()
        do_batch_scan = c_top4.button(_["scan_btn"], type="primary", use_container_width=True)
        if c_top5.button(_["refresh_btn"], use_container_width=True):
            fetch_live_wire_feed.clear()
            fetch_ticker_specific_news.clear()
            fetch_brief_news.clear()
            fetch_live_market_tape.clear()
            st.session_state.live_visible_count = 50
            st.rerun()

        with st.expander(_["noise_exp"], expanded=False):
            cn1, cn2 = st.columns([4, 1.2])
            st.session_state.live_custom_block = cn1.text_input(
                _["noise_inp"],
                value=st.session_state.live_custom_block,
                placeholder=_["noise_ph"]
            )
            if st.session_state.live_hidden_ids:
                with cn2:
                    st.markdown('<div style="padding-top:28px;"></div>', unsafe_allow_html=True)
                    if st.button(_["noise_reset"], use_container_width=True):
                        st.session_state.live_hidden_ids = set()
                        st.rerun()

        detected_ticker = None
        detected_company = None
        if q_raw and re.fullmatch(r"[A-Za-z]{1,5}(?:\.[A-Za-z]{1,2})?", q_raw):
            cand_sym = q_raw.upper()
            if cand_sym not in COMMON_NON_TICKER_WORDS:
                comp_name = resolve_ticker_company_name(cand_sym)
                if comp_name:
                    detected_ticker = cand_sym
                    detected_company = comp_name

        if detected_ticker:
            with st.spinner(_["spin_ticker_search"].format(tkr=detected_ticker)):
                wire_items = fetch_ticker_specific_news(detected_ticker, detected_company)
            if detected_company and detected_company.upper() != detected_ticker:
                st.caption(_["ticker_match_info"].format(tkr=detected_ticker, name=detected_company))
        else:
            with st.spinner(_["spin_search"]):
                wire_items = fetch_live_wire_feed(tuple(tickers))

        custom_blocks = [w.strip().lower() for w in st.session_state.live_custom_block.split(",") if w.strip()]
        now_ts = datetime.now(ZoneInfo("UTC")).timestamp()
        time_cutoffs = {"6H": 6 * 3600, "24H": 24 * 3600, "72H": 72 * 3600}

        search_regex = None
        if q_filter:
            terms = [re.escape(q_filter)]
            if detected_company and detected_company.lower() != q_filter:
                terms.append(re.escape(detected_company.lower()))
            search_regex = re.compile(r"\b(?:" + "|".join(terms) + r")\b", re.IGNORECASE)

        filtered_wire = []
        for it in wire_items:
            if it["id"] in st.session_state.live_hidden_ids:
                continue
            if custom_blocks and any(b in it["title"].lower() for b in custom_blocks):
                continue
            if sel_time_key in time_cutoffs and (now_ts - it["_ts"]) > time_cutoffs[sel_time_key]:
                continue
            if not detected_ticker:
                if sel_filter_key == "WATCHLIST":
                    tk_hit = (it.get("ticker") or "").upper()
                    if tk_hit not in portfolio_set and tk_hit not in watchlist_set:
                        continue
                elif sel_filter_key != "ALL" and it.get("topic_key") != sel_filter_key:
                    continue
            if q_filter:
                if detected_ticker and (it.get("ticker") or "").upper() == detected_ticker:
                    pass
                else:
                    hay = f"{it['title']} {it['summary']} {it.get('ticker') or ''}"
                    if search_regex and not search_regex.search(hay):
                        continue
            filtered_wire.append(it)

        if do_batch_scan and filtered_wire:
            to_scan = [it for it in filtered_wire[:25] if it["id"] not in st.session_state.live_quick_scores]
            if to_scan:
                with st.spinner(_["scan_spin"]):
                    sc_map, sc_err = batch_scan_headlines(to_scan, api_key, model_provider, selected_model)
                if sc_err:
                    st.error(f"{_['err_ai']} {sc_err}")
                else:
                    st.session_state.live_quick_scores.update(sc_map)
                    st.rerun()

        # --- TELEMETRY & SENTIMENT BAR ---
        unique_analyzed = {}
        for k_cache, c_val in st.session_state.live_analyzed_cache.items():
            rid = c_val.get("raw_id")
            if not rid:
                continue
            if rid not in unique_analyzed or c_val.get("lang") == current_lang:
                unique_analyzed[rid] = c_val

        combined_scores = {}
        for rid, qv in st.session_state.live_quick_scores.items():
            if rid not in st.session_state.live_excluded_sentiment:
                combined_scores[rid] = float(qv.get("score", 0.0))
        for rid, c_obj in unique_analyzed.items():
            if rid not in st.session_state.live_excluded_sentiment:
                combined_scores[rid] = float(c_obj.get("sentiment_score", 0.0))

        tot_sc = sum(combined_scores.values())
        cnt_sc = len(combined_scores)
        reg_lbl = "RISK-ON" if tot_sc > 0.02 else ("RISK-OFF" if tot_sc < -0.02 else "NEUTRAL")
        fresh_cnt = sum(1 for it in filtered_wire if (now_ts - it["_ts"]) <= 3 * 3600)
        wl_cnt = sum(1 for it in wire_items if (it.get("ticker") or "").upper() in (portfolio_set | watchlist_set))

        km1, km2, km3, km4 = st.columns(4)
        km1.metric(_["m_total"], f"{len(filtered_wire)}")
        km2.metric(_["m_fresh"], f"{fresh_cnt}")
        km3.metric(_["m_wl"], f"{wl_cnt}")
        km4.metric(_["m_sent"], f"{tot_sc:+.4f}", f"{reg_lbl} ({cnt_sc}x)", delta_color="off")

        if unique_analyzed:
            with st.expander(_["sent_mgr_exp"].format(cnt=len(unique_analyzed)), expanded=False):
                for rid, c_obj in unique_analyzed.items():
                    is_in = rid not in st.session_state.live_excluded_sentiment
                    m1, m2 = st.columns([5.2, 1.2])
                    sc_v = float(c_obj.get("sentiment_score", 0.0))
                    tag_ex = "" if is_in else f" *{_['sent_excluded_tag']}*"
                    disp_mgr_title = c_obj.get("hlavni_nadpis") if c_obj.get("lang") == current_lang else c_obj.get("title", c_obj.get("hlavni_nadpis", ""))
                    m1.markdown(f"`{sc_v:+.4f}` · **{disp_mgr_title}**{tag_ex}")
                    tog_lbl = _["sent_remove"] if is_in else ("+ Zahrnout" if current_lang == "CZ" else "+ Include")
                    if m2.button(tog_lbl, key=f"mgr_sent_{rid}", use_container_width=True):
                        if is_in:
                            st.session_state.live_excluded_sentiment.add(rid)
                        else:
                            st.session_state.live_excluded_sentiment.remove(rid)
                        st.rerun()

        if not filtered_wire:
            st.info(_["err_news"])
        else:
            shown_items = filtered_wire[:st.session_state.live_visible_count]
            st.caption(_["feed_count"].format(shown=len(shown_items), total=len(filtered_wire)))

            for it in shown_items:
                cached_c = st.session_state.live_analyzed_cache.get(f"{it['id']}_{current_lang}") or unique_analyzed.get(it["id"])
                quick_c = st.session_state.live_quick_scores.get(it["id"])
                disp_title = cached_c["hlavni_nadpis"] if (cached_c and cached_c.get("lang") == current_lang) else it["title"]
                pub_show = it["pub_en"] if current_lang == "EN" else it["pub_cz"]
                age_tag = format_age_short(it["_ts"])

                tk_u = (it.get("ticker") or "").upper()
                if tk_u in portfolio_set:
                    tkr_badge = f'  <span class="badge-ptf">PTF · {tk_u}</span>'
                elif tk_u in watchlist_set:
                    tkr_badge = f'  <span class="badge-wl">WL · {tk_u}</span>'
                elif tk_u:
                    tkr_badge = f'  ·  <b>{tk_u}</b>'
                else:
                    tkr_badge = ""

                if cached_c:
                    sc = float(cached_c["sentiment_score"])
                    sc_col = "#22C55E" if sc > 0.005 else ("#EF4444" if sc < -0.005 else "#A1A1AA")
                    ex_note = f' <span style="color:#71717A;">{_["sent_excluded_tag"]}</span>' if it["id"] in st.session_state.live_excluded_sentiment else ""
                    sc_html = f'  ·  <span style="color:{sc_col}; font-weight:600;">{cached_c["kategorie"]} {sc:+.4f}</span>{ex_note}'
                elif quick_c:
                    sc = float(quick_c["score"])
                    sc_col = "#22C55E" if sc > 0.005 else ("#EF4444" if sc < -0.005 else "#A1A1AA")
                    imp_html = ' <span class="badge-imp-high">HIGH</span>' if quick_c.get("impact") == "HIGH" else ""
                    topic_lbl = fmap.get(it.get("topic_key", "MARKET"), fmap["MARKET"])
                    sc_html = f'  ·  <span style="color:#A1A1AA;">{topic_lbl}</span>  <span style="color:{sc_col}; font-weight:600;">{sc:+.4f}</span>{imp_html}'
                else:
                    topic_lbl = fmap.get(it.get("topic_key", "MARKET"), fmap["MARKET"])
                    sc_html = f'  ·  <span style="color:#A1A1AA;">{topic_lbl}</span>'

                r1, r2, r3 = st.columns([5.2, 1.2, 0.35])
                with r1:
                    st.markdown(
                        f'<div class="news-feed-row">'
                        f'<div class="news-time" style="margin-bottom:2px;"><b>{age_tag}</b>  ·  {pub_show}  ·  {it["source"]}{tkr_badge}{sc_html}</div>'
                        f'<div class="news-feed-title">{disp_title}</div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                with r2:
                    st.markdown('<div style="padding-top:14px;"></div>', unsafe_allow_html=True)
                    btn_txt = _["open_cached"] if cached_c else _["open_card"]
                    if st.button(btn_txt, key=f"open_wire_{it['id']}", use_container_width=True):
                        st.session_state.live_selected_item = it
                        st.rerun()
                with r3:
                    st.markdown('<div style="padding-top:14px;"></div>', unsafe_allow_html=True)
                    if st.button("✕", key=f"hide_wire_{it['id']}", use_container_width=True):
                        st.session_state.live_hidden_ids.add(it["id"])
                        st.rerun()

            if len(filtered_wire) > st.session_state.live_visible_count:
                st.markdown('<div style="padding-top:10px;"></div>', unsafe_allow_html=True)
                if st.button(_["load_more"], use_container_width=True):
                    st.session_state.live_visible_count += 50
                    st.rerun()

with tab_gen:
    mode = st.radio(_["mode_lbl"], [_["mode_macro"], _["mode_stock"]], horizontal=True)
    is_macro = (mode == _["mode_macro"])

    target_label = None
    search_query = ""
    btn_label = _["btn_ai_global"] if is_macro else _["btn_ai_stock"]

    if is_macro:
        custom_topic = st.text_input(_["macro_custom"], placeholder=_["macro_ph"]).strip()
        if custom_topic:
            target_label = custom_topic
            search_query = custom_topic
        else:
            target_label = _["global_topic_lbl"]
            search_query = ""
    else:
        c1, c2 = st.columns([1.2, 1.2])
        custom_val = c1.text_input(_["tick_cust"], placeholder=_["tick_ph"])
        dropdown_val = c2.selectbox(_["tick_db"], tickers, index=None, placeholder=_["db_ph"])
        vybrany_ticker = custom_val.strip().upper() if custom_val.strip() else dropdown_val
        target_label = vybrany_ticker
        search_query = vybrany_ticker or ""

    if target_label:
        if st.button(btn_label, use_container_width=True, type="primary"):
            with st.spinner(_["spin_search"]):
                news_data = fetch_brief_news(search_query, is_ticker=(not is_macro), user_tickers_tuple=tuple(tickers))
                market_tape = fetch_live_market_tape()
            if not news_data:
                st.warning(_["err_news"])
            else:
                lines_brief = []
                for n in news_data:
                    tag_t = f"[{n.get('topic_key', 'MARKET')}]"
                    tkr_t = f" ({n['ticker']})" if n.get("ticker") else ""
                    snip = f" — {n['summary']}" if n.get("summary") else ""
                    lines_brief.append(f"- {n['pub_time_str']} {tag_t}{tkr_t} ({n['publisher']}): {n['title']}{snip}")
                agregovany_text = "\n".join(lines_brief)
                typ_str = "MARKET BRIEF" if is_macro else "AKCIE"

                with st.spinner(_["spin_brief_ai"] if is_macro else _["spin_ai"]):
                    analyza = generuj_ai_report(
                        target_label, typ_str, agregovany_text, market_tape,
                        api_key, model_provider, selected_model, current_lang,
                        portfolio_tickers, watchlist_tickers
                    )
                    if "error" not in analyza:
                        now_dt = datetime.now(ZoneInfo("Europe/Prague"))
                        rep_id = f"{now_dt.strftime('%Y%m%d_%H%M%S')}_{'GLOBAL' if is_macro else target_label}"
                        try:
                            sc_num = float(analyza.get("sentiment_skore", 0.0))
                        except Exception:
                            sc_num = 0.0
                        st.session_state.lab_current_report = {
                            "id": rep_id,
                            "datum": now_dt.strftime("%d. %m. %Y %H:%M"),
                            "typ": typ_str,
                            "tema": target_label,
                            "hlavni_nadpis": analyza.get("hlavni_nadpis", ""),
                            "rezim": analyza.get("rezim", "NEUTRAL"),
                            "sentiment_skore": sc_num,
                            "market_tape": market_tape,
                            "hlavni_obraz": analyza.get("hlavni_obraz", ""),
                            "makro_fed": analyza.get("makro_fed", ""),
                            "akcie_sektory": analyza.get("akcie_sektory", ""),
                            "geopolitika_komodity": analyza.get("geopolitika_komodity", ""),
                            "dopad_portfolio": analyza.get("dopad_portfolio", ""),
                            "co_se_stalo": analyza.get("co_se_stalo", ""),
                            "proc_to_hybe_trhem": analyza.get("proc_to_hybe_trhem", ""),
                            "na_co_se_zamerit": analyza.get("na_co_se_zamerit", ""),
                            "zdroje": news_data
                        }
                        st.session_state.lab_chat = []
                        st.session_state.lab_saved_id = None
                    else:
                        st.error(f"{_['err_ai']} {analyza['error']}")

    if st.session_state.lab_current_report:
        rep = st.session_state.lab_current_report
        vykresli_report_kartu(rep)

        if st.session_state.lab_saved_id == rep["id"]:
            st.info(_["already_saved"])
        else:
            if st.button(_["btn_save"]):
                archive = load_archive()
                archive.insert(0, rep)
                save_archive(archive, commit_msg=f"AI Radar: Uložen report {rep['tema']}")
                st.session_state.lab_saved_id = rep["id"]
                st.success(_["saved_ok"])

        st.markdown(f'<div class="brief-sec-label">{_["chat_h"]}</div>', unsafe_allow_html=True)
        for msg in st.session_state.lab_chat:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if prompt := st.chat_input(_["chat_ph"], key="gen_chat_input"):
            st.session_state.lab_chat.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                with st.spinner(_["spin_chat"]):
                    odpoved = chat_s_ai(prompt, json.dumps(rep, ensure_ascii=False, default=str), st.session_state.lab_chat[:-1], api_key, model_provider, selected_model, current_lang)
                    st.markdown(odpoved)
            if not odpoved.startswith("AI Error"):
                st.session_state.lab_chat.append({"role": "assistant", "content": odpoved})

with tab_lib:
    archive = load_archive()

    if not archive:
        st.info(_["lib_empty"])
    else:
        selected_rep = next((r for r in archive if r.get("id") == st.session_state.lib_selected_id), None)

        if selected_rep:
            col_back, col_del = st.columns([5, 1])
            if col_back.button(_["lib_back"]):
                st.session_state.lib_selected_id = None
                st.session_state.lib_chat = []
                st.rerun()
            if col_del.button(_["lib_del"], use_container_width=True):
                new_archive = [r for r in archive if r.get("id") != selected_rep["id"]]
                save_archive(new_archive, commit_msg=f"AI Radar: Smazán report {selected_rep.get('tema')}")
                st.session_state.lib_selected_id = None
                st.session_state.lib_chat = []
                st.success(_["lib_deleted"])
                st.rerun()

            vykresli_report_kartu(selected_rep)

            st.markdown(f'<div class="brief-sec-label">{_["chat_h"]}</div>', unsafe_allow_html=True)
            for msg in st.session_state.lib_chat:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            if prompt_lib := st.chat_input(_["chat_ph"], key="lib_chat_input"):
                st.session_state.lib_chat.append({"role": "user", "content": prompt_lib})
                with st.chat_message("user"):
                    st.markdown(prompt_lib)
                with st.chat_message("assistant"):
                    with st.spinner(_["spin_chat"]):
                        odpoved = chat_s_ai(prompt_lib, json.dumps(selected_rep, ensure_ascii=False, default=str), st.session_state.lib_chat[:-1], api_key, model_provider, selected_model, current_lang)
                        st.markdown(odpoved)
                if not odpoved.startswith("AI Error"):
                    st.session_state.lib_chat.append({"role": "assistant", "content": odpoved})
        else:
            f1, f2 = st.columns([1.2, 2.8])
            filtr_opts = [_["lib_all"], _["lib_card_lbl"], _["lib_macro_lbl"], _["lib_stock_lbl"]]
            typ_filtr = f1.selectbox(_["lib_filter"], filtr_opts)
            hledat = f2.text_input(_["lib_search"], placeholder=_["lib_search_ph"]).strip().lower()

            filtered = []
            for r in archive:
                r_typ = r.get("typ", "")
                if typ_filtr == _["lib_card_lbl"] and r_typ not in ("ZPRÁVA (AI)", "AI NEWS CARD", "MOODIX KARTA"):
                    continue
                if typ_filtr == _["lib_macro_lbl"] and r_typ != "MARKET BRIEF":
                    continue
                if typ_filtr == _["lib_stock_lbl"] and r_typ not in ("AKCIE", "EQUITY"):
                    continue
                if hledat:
                    haystack = f"{r.get('tema', '')} {r.get('hlavni_nadpis', '')} {r.get('hlavni_obraz', '')} {r.get('co_se_stalo', '')}".lower()
                    if hledat not in haystack:
                        continue
                filtered.append(r)

            st.markdown(f'<div class="brief-sec-label">{_["lib_saved_h"]} · {len(filtered)}</div>', unsafe_allow_html=True)
            for item in filtered:
                skore = float(item.get("sentiment_skore", 0.0))
                rezim = item.get("rezim", "NEUTRAL").upper()
                badge_color = "#22C55E" if (rezim == "RISK-ON" or skore > 0.005) else "#EF4444" if (rezim == "RISK-OFF" or skore < -0.005) else "#A1A1AA"

                c_info, c_btn = st.columns([6, 1])
                with c_info:
                    row_html = (
                        f'<div class="brief-lib-row">'
                        f'<div class="brief-meta" style="margin-bottom:4px;">'
                        f'{item.get("datum", "")}  ·  {item.get("typ", "")}  ·  {item.get("tema", "")}  ·  '
                        f'<span style="color:{badge_color}; font-weight:600;">{rezim} {skore:+.4f}</span>'
                        f'</div>'
                        f'<div class="brief-lib-title">{item.get("hlavni_nadpis", "")}</div>'
                        f'</div>'
                    )
                    st.markdown(row_html, unsafe_allow_html=True)
                with c_btn:
                    st.markdown('<div style="padding-top:18px;"></div>', unsafe_allow_html=True)
                    if st.button(_["lib_open"], key=f"open_{item.get('id')}", use_container_width=True):
                        st.session_state.lib_selected_id = item.get("id")
                        st.session_state.lib_chat = []
                        st.rerun()