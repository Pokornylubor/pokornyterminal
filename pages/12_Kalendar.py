import json
import os
import random
import sys
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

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
EARNINGS_FILE = os.path.join(hlavni_slozka, "data", "earnings_calendar.json")
MACRO_FILE = os.path.join(hlavni_slozka, "data", "macro_calendar.json")

import menu

menu.vykresli_menu()

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

/* 5-day Earnings grid */
.cal-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    background-color: #0D0F12;
    border: 1px solid #232730;
    border-radius: 8px;
    overflow: hidden;
    margin: 12px 0 18px 0;
}
@media (max-width: 1150px) { .cal-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 680px)  { .cal-grid { grid-template-columns: 1fr; } }
.cal-col { border-right: 1px solid #1D2129; min-height: 260px; display: flex; flex-direction: column; }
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
.cal-slots { display: grid; grid-template-columns: 1fr 1fr; flex: 1; }
.cal-slot { padding: 8px 6px; border-right: 1px dashed #1D2129; }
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
.cal-tile-hi { border-color: rgba(251, 191, 36, 0.65); background-color: rgba(251, 191, 36, 0.08); }
.cal-tile-logo { width: 24px; height: 24px; object-fit: contain; border-radius: 4px; background: #181B20; margin: 0 auto 4px auto; display: block; }
.cal-tile-tkr { font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; font-weight: 700; color: #60A5FA; line-height: 1.15; }
.cal-tile-name { font-size: 0.63rem; color: #A1A1AA; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cal-tile-eps { font-family: 'JetBrains Mono', monospace; font-size: 0.62rem; color: #E4E4E7; margin-top: 2px; }

/* Macro table */
.mac-wrap { background-color: #0D0F12; border: 1px solid #232730; border-radius: 8px; overflow-x: auto; margin: 10px 0 18px 0; }
.mac-table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
.mac-table th {
    background-color: #141820;
    color: #A1A1AA;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    text-transform: uppercase;
    padding: 9px 12px;
    border-bottom: 1px solid #232730;
    text-align: left;
    white-space: nowrap;
}
.mac-table th.num, .mac-table td.num { text-align: right; font-family: 'JetBrains Mono', monospace; }
.mac-table td { padding: 8px 12px; border-bottom: 1px solid #181C24; color: #E4E4E7; vertical-align: middle; }
.mac-table tr:hover td { background-color: #13171F; }
.mac-date { font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; color: #71717A; white-space: nowrap; }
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
.imp-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
.imp-high { background: #EF4444; }
.imp-med  { background: #F59E0B; }
.imp-low  { background: #EAB308; }
.imp-hol  { background: #71717A; }

/* Generic list & header */
.cal-day-hdr { font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; font-weight: 600; color: #71717A; text-transform: uppercase; letter-spacing: 0.08em; margin: 18px 0 8px 0; }
.cal-group-box { background-color: #0D0F12; border: 1px solid #1F2227; border-radius: 8px; overflow: hidden; margin-bottom: 14px; }
.cal-row { display: flex; align-items: center; justify-content: space-between; padding: 10px 16px; border-bottom: 1px solid #181B20; gap: 12px; }
.cal-row:last-child { border-bottom: none; }
.cal-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
.cal-ticker { font-family: 'JetBrains Mono', monospace; font-size: 0.88rem; font-weight: 700; color: #60A5FA; min-width: 64px; }
.cal-name { font-size: 0.86rem; color: #D4D4D8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cal-right { display: flex; align-items: center; gap: 16px; font-family: 'JetBrains Mono', monospace; font-size: 0.80rem; color: #F4F4F5; }
.cal-badge { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; background: #181B20; border: 1px solid #272A30; color: #A1A1AA; }
.cal-badge-bmo { color: #38BDF8; border-color: rgba(56,189,248,0.35); background: rgba(56,189,248,0.10); }
.cal-badge-amc { color: #C084FC; border-color: rgba(192,132,252,0.35); background: rgba(192,132,252,0.10); }
.cal-badge-wl  { color: #FBBF24; border-color: rgba(251,191,36,0.35); background: rgba(251,191,36,0.10); }
.cal-legend { background-color: #0D0F12; border: 1px solid #1F2227; border-radius: 8px; padding: 10px 14px; margin: 8px 0 12px 0; display: flex; flex-wrap: wrap; gap: 18px; font-size: 0.80rem; color: #A1A1AA; }
.cal-legend > div { display: flex; align-items: center; gap: 7px; }
.cal-week-title { text-align: center; font-family: 'JetBrains Mono', monospace; font-size: 0.92rem; font-weight: 600; color: #F4F4F5; padding-top: 6px; }
.cal-week-sub   { text-align: center; font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; color: #71717A; }
.cal-meta       { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #71717A; text-align: right; margin-top: 4px; }
</style>
""",
    unsafe_allow_html=True,
)

current_lang = st.session_state.get("lang", "CZ")

TEXTS = {
    "CZ": {
        "title": "KALENDÁŘ",
        "desc": "Týdenní výsledky firem a makroekonomická tabulka aktualizovaná automaticky přes GitHub Actions.",
        "tab_earn": "Výsledky (Earnings)",
        "tab_macro": "Makro",
        "prev": "← Předchozí",
        "next": "Další →",
        "this_w": "Tento týden",
        "prev_w": "Minulý týden",
        "next_w": "Příští týden",
        "today": "Aktuální",
        "all": "Vše",
        "port": "Moje Portfolio",
        "wl": "Můj Watchlist",
        "grid": "Mřížka",
        "list": "Seznam",
        "bmo": "Before Open",
        "amc": "After Close",
        "search": "Filtrovat ticker, měnu nebo událost...",
        "empty_e": "Pro zvolený týden a filtr nejsou k dispozici žádné výsledky.",
        "empty_m": "Pro zvolený týden a filtr nejsou k dispozici žádné makro události.",
        "no_data": "Datové soubory v `data/` zatím neexistují. Spusť jednou ručně workflow **Update Calendar Data** v GitHub → Actions.",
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
        "leg_h": "<b>Červená:</b> Vysoký dopad (CPI, sazby, centrální banky, NFP, HDP).",
        "leg_m": "<b>Oranžová:</b> Střední dopad (PMI, průmysl, maloobchod, claims).",
        "leg_l": "<b>Žlutá:</b> Nízký dopad.",
        "leg_hol": "<b>Šedá:</b> Bankovní svátek.",
        "ai_btn": "AI souhrn týdne (jen ověřená data)",
        "ai_spin": "AI vyhodnocuje týden...",
        "ai_missing": "Chybí GROQ_API_KEY nebo vybraný model v Nastavení.",
    },
    "EN": {
        "title": "CALENDAR",
        "desc": "Weekly earnings grid & macroeconomic table updated automatically via GitHub Actions.",
        "tab_earn": "Earnings",
        "tab_macro": "Macro",
        "prev": "← Prev",
        "next": "Next →",
        "this_w": "This week",
        "prev_w": "Last week",
        "next_w": "Next week",
        "today": "Current",
        "all": "All",
        "port": "My Portfolio",
        "wl": "My Watchlist",
        "grid": "Grid",
        "list": "List",
        "bmo": "Before Open",
        "amc": "After Close",
        "search": "Filter ticker, currency, or event...",
        "empty_e": "No earnings releases found for this week and filter.",
        "empty_m": "No macro events found for this week and filter.",
        "no_data": "Data files in `data/` do not exist yet. Run **Update Calendar Data** once in GitHub → Actions.",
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
        "leg_h": "<b>Red:</b> High impact (CPI, rates, central banks, NFP, GDP).",
        "leg_m": "<b>Orange:</b> Medium impact (PMI, manufacturing, retail sales, claims).",
        "leg_l": "<b>Yellow:</b> Low impact.",
        "leg_hol": "<b>Gray:</b> Bank holiday.",
        "ai_btn": "AI Weekly Summary (verified data only)",
        "ai_spin": "AI is summarizing the week...",
        "ai_missing": "Missing GROQ_API_KEY or selected model in Settings.",
    },
}
T = TEXTS.get(current_lang, TEXTS["CZ"])

MAJOR_CCYS = ["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY", "NZD"]
CZ_WD = ["Po", "Út", "St", "Čt", "Pá", "So", "Ne"]
EN_WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
CZ_M = ["", "Led", "Úno", "Bře", "Dub", "Kvě", "Čvn", "Čvc", "Srp", "Zář", "Říj", "Lis", "Pro"]
EN_M = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_day_short(d_obj) -> str:
    if current_lang == "CZ":
        return f"{CZ_WD[d_obj.weekday()]} {d_obj.day}. {CZ_M[d_obj.month]}"
    return f"{EN_WD[d_obj.weekday()]} {EN_M[d_obj.month]} {d_obj.day}"


def fmt_mcap(val) -> str:
    try:
        n = float(val)
        if n >= 1e12:
            return f"${n/1e12:.2f}T"
        if n >= 1e9:
            return f"${n/1e9:.1f}B"
        if n >= 1e6:
            return f"${n/1e6:.0f}M"
    except Exception:
        pass
    return ""


def load_json(path: str) -> dict:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


app_data = load_json(WATCHLIST_FILE)
portfolio_tickers = [str(x).upper().strip() for x in app_data.get("portfolio", []) if x]
watchlist_tickers = [str(x).upper().strip() for x in app_data.get("watchlist", []) if x]
user_set = set(portfolio_tickers + watchlist_tickers)
saved_settings = app_data.get("settings", {})

api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

earn_data = load_json(EARNINGS_FILE)
macro_data = load_json(MACRO_FILE)

st.title(T["title"])
st.caption(T["desc"])

if not earn_data and not macro_data:
    st.warning(T["no_data"])
    st.stop()

# --- WEEK NAVIGATION ---
today_prg = datetime.now(ZoneInfo("Europe/Prague")).date()
default_offset = 1 if today_prg.weekday() >= 5 else 0
if "cal_week_offset" not in st.session_state:
    st.session_state.cal_week_offset = default_offset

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

upd_e = earn_data.get("updated_at", "—")
upd_m = macro_data.get("updated_at", "—")
st.markdown(f'<div class="cal-meta">Earnings: {upd_e} · Makro: {upd_m}</div>', unsafe_allow_html=True)
st.markdown("---")

week_earnings = [x for x in earn_data.get("items", []) if mon_str <= x.get("date", "") <= sun_str]
week_macro = [x for x in macro_data.get("items", []) if mon_str <= x.get("date", "") <= sun_str]

tab_earn, tab_macro = st.tabs([T["tab_earn"], T["tab_macro"]])

# --- TAB 1: EARNINGS ---
with tab_earn:
    fc1, fc2, fc3, fc4 = st.columns([1.6, 1.1, 1.1, 1.4])
    scope = fc1.radio("SCOPE", [T["all"], T["port"], T["wl"]], horizontal=True, label_visibility="collapsed")
    view_mode = fc2.radio("VIEW", [T["grid"], T["list"]], horizontal=True, label_visibility="collapsed")
    min_cap_lbl = fc3.selectbox("MCAP", ["$1B+", "$300M+", "$10B+", "Vše"], label_visibility="collapsed")
    q_e = fc4.text_input("QE", placeholder=T["search"], label_visibility="collapsed").strip().lower()

    min_cap_map = {"$1B+": 1e9, "$300M+": 3e8, "$10B+": 1e10, "Vše": 0.0}
    min_cap = min_cap_map[min_cap_lbl]

    earn_rows = []
    for it in week_earnings:
        tk = it["ticker"]
        if scope == T["port"] and tk not in portfolio_tickers:
            continue
        if scope == T["wl"] and tk not in watchlist_tickers:
            continue
        if tk not in user_set and (it.get("market_cap") or 0.0) < min_cap:
            continue
        if q_e and q_e not in tk.lower() and q_e not in it.get("name", "").lower():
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

            def _cards(lst: list[dict]) -> str:
                out = []
                for x in lst:
                    tk = x["ticker"]
                    hi = "cal-tile-hi" if tk in user_set else ""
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
                        f'<div class="cal-tile-name">{x.get("name", tk)}</div>'
                        f'{f"<div class=\'cal-tile-eps\'>{eps_txt}</div>" if eps_txt else ""}'
                        f"</div>"
                    )
                return "".join(out)

            cols_html.append(
                f'<div class="cal-col">'
                f'<div class="cal-col-hdr">{fmt_day_short(d_obj)}</div>'
                f'<div class="cal-slots">'
                f'<div class="cal-slot"><div class="cal-slot-lbl">{T["bmo"]}</div>{_cards(bmo_items)}</div>'
                f'<div class="cal-slot"><div class="cal-slot-lbl">{T["amc"]}</div>{_cards(amc_items)}</div>'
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
            st.markdown(f'<div class="cal-day-hdr">{fmt_day_short(d_obj)} · {len(by_d[d_iso])}</div>', unsafe_allow_html=True)
            rows = ['<div class="cal-group-box">']
            for x in by_d[d_iso]:
                tk = x["ticker"]
                is_bmo = x.get("session") == "BMO"
                sess_lbl = T["bmo"] if is_bmo else T["amc"]
                s_cls = "cal-badge-bmo" if is_bmo else "cal-badge-amc"
                wl_b = '<span class="cal-badge cal-badge-wl">PORTFOLIO</span>' if tk in portfolio_tickers else ('<span class="cal-badge cal-badge-wl">WATCHLIST</span>' if tk in watchlist_tickers else "")
                eps_s = f'EPS {x["eps_act"]:.2f}' if x.get("eps_act") is not None else (f'Est {x["eps_est"]:.2f}' if x.get("eps_est") is not None else "—")
                mc_s = fmt_mcap(x.get("market_cap"))
                rows.append(
                    f'<div class="cal-row">'
                    f'<div class="cal-left"><span class="cal-ticker">{tk}</span><span class="cal-name">{x.get("name", tk)}</span><span class="cal-badge {s_cls}">{sess_lbl}</span>{wl_b}</div>'
                    f'<div class="cal-right"><span>{eps_s}</span>{f"<span style=\'color:#71717A;\'>{mc_s}</span>" if mc_s else ""}</div></div>'
                )
            rows.append("</div>")
            st.markdown("".join(rows), unsafe_allow_html=True)

# --- TAB 2: MACRO ---
with tab_macro:
    st.markdown(
        f'<div class="cal-legend">'
        f'<div><span class="imp-dot imp-high"></span><span>{T["leg_h"]}</span></div>'
        f'<div><span class="imp-dot imp-med"></span><span>{T["leg_m"]}</span></div>'
        f'<div><span class="imp-dot imp-low"></span><span>{T["leg_l"]}</span></div>'
        f'<div><span class="imp-dot imp-hol"></span><span>{T["leg_hol"]}</span></div>'
        f"</div>",
        unsafe_allow_html=True,
    )
    mc1, mc2, mc3 = st.columns([1.5, 2.0, 1.3])
    imp_f = mc1.radio("IMP", [T["imp_all"], T["imp_hm"], T["imp_h"]], horizontal=True, label_visibility="collapsed")
    sel_ccys = mc2.multiselect("CCY", MAJOR_CCYS, default=MAJOR_CCYS, label_visibility="collapsed")
    q_m = mc3.text_input("QM", placeholder=T["search"], label_visibility="collapsed").strip().lower()

    mac_rows = []
    for ev in week_macro:
        imp = ev.get("impact", "LOW")
        if imp_f == T["imp_h"] and imp != "HIGH":
            continue
        if imp_f == T["imp_hm"] and imp not in ("HIGH", "MEDIUM"):
            continue
        if sel_ccys and ev.get("ccy") not in sel_ccys and ev.get("ccy") != "ALL":
            continue
        if q_m and q_m not in ev.get("event", "").lower() and q_m not in ev.get("ccy", "").lower():
            continue
        mac_rows.append(ev)

    if not mac_rows:
        st.info(T["empty_m"])
    else:
        body = []
        for ev in mac_rows:
            imp = ev.get("impact", "LOW")
            dot_cls = "imp-high" if imp == "HIGH" else ("imp-med" if imp == "MEDIUM" else ("imp-hol" if imp == "HOLIDAY" else "imp-low"))
            d_obj = datetime.strptime(ev["date"], "%Y-%m-%d").date()
            ccy_html = f'<span class="mac-ccy">{ev.get("ccy", "")}</span>' if ev.get("ccy") else ""
            body.append(
                "<tr>"
                f'<td class="mac-date">{fmt_day_short(d_obj)}</td>'
                f'<td class="mac-date">{ev.get("time", "")}</td>'
                f"<td>{ccy_html}</td>"
                f'<td><span class="imp-dot {dot_cls}"></span></td>'
                f"<td>{ev.get('event', '')}</td>"
                f'<td class="num"><b>{ev.get("actual", "")}</b></td>'
                f'<td class="num">{ev.get("forecast", "")}</td>'
                f'<td class="num" style="color:#71717A;">{ev.get("previous", "")}</td>'
                "</tr>"
            )
        table_html = (
            '<div class="mac-wrap"><table class="mac-table"><thead><tr>'
            f'<th>{T["col_date"]}</th><th>{T["col_time"]}</th><th>{T["col_ccy"]}</th><th>{T["col_imp"]}</th>'
            f'<th>{T["col_event"]}</th><th class="num">{T["col_act"]}</th><th class="num">{T["col_fcst"]}</th><th class="num">{T["col_prev"]}</th>'
            f'</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
        )
        st.markdown(table_html, unsafe_allow_html=True)

# --- AI SUMMARY ---
st.markdown("---")
if st.button(T["ai_btn"], use_container_width=True):
    if not api_key or not selected_model:
        st.warning(T["ai_missing"])
    else:
        with st.spinner(T["ai_spin"]):
            ctx = json.dumps(
                {
                    "week": f"{mon_str}..{sun_str}",
                    "my_portfolio_watchlist": [e for e in week_earnings if e["ticker"] in user_set],
                    "top_earnings": week_earnings[:20],
                    "macro_high": [m for m in week_macro if m.get("impact") == "HIGH"][:20],
                },
                ensure_ascii=False,
            )
            url = (
                "https://api.groq.com/openai/v1/chat/completions"
                if model_provider == "Groq"
                else "https://api.openai.com/v1/chat/completions"
            )
            payload = json.dumps(
                {
                    "model": selected_model,
                    "messages": [{"role": "user", "content": f"Shrň POUZE ověřená data z JSONu pro týden {mon_str}..{sun_str}. Nic si nevymýšlej.\n{ctx}"}],
                    "temperature": 0.15,
                    "max_tokens": 800,
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    res = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]
                with st.container(border=True):
                    st.markdown(res)
            except Exception as e:
                st.error(f"AI Error: {e}")