import json
import os
import random
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests
import streamlit as st
import streamlit.components.v1 as components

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
]

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

.stApp { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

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
    border-color: rgba(251, 191, 36, 0.65);
    background-color: rgba(251, 191, 36, 0.08);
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
    font-size: 0.78rem;
    font-weight: 700;
    color: #60A5FA;
    line-height: 1.15;
}
.cal-tile-eps {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.62rem;
    color: #D4D4D8;
    margin-top: 2px;
}
.cal-tile-rev {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.60rem;
    color: #71717A;
}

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
.cal-row:hover { background-color: #13161B; }
.cal-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
.cal-ticker { font-family: 'JetBrains Mono', monospace; font-size: 0.88rem; font-weight: 700; color: #60A5FA; min-width: 68px; }
.cal-right { display: flex; align-items: center; gap: 16px; font-family: 'JetBrains Mono', monospace; font-size: 0.80rem; color: #F4F4F5; }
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
.cal-badge-wl  { color: #FBBF24; border-color: rgba(251,191,36,0.35); background: rgba(251,191,36,0.10); }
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
        "desc": "Týdenní přehled výsledků firem (mřížka i seznam) a živý makroekonomický kalendář.",
        "reload": "Načíst / Aktualizovat",
        "cache": "Paměť výsledků: {ts} (auto-obnova po 02:00 SEČ)",
        "tab_earn": "Výsledky (Earnings)",
        "tab_macro": "Makro",
        "prev": "← Předchozí",
        "next": "Další →",
        "this_w": "Tento týden",
        "prev_w": "Minulý týden",
        "next_w": "Příští týden",
        "today": "Aktuální týden",
        "all": "Vše",
        "port": "Moje Portfolio",
        "wl": "Můj Watchlist",
        "grid": "Mřížka",
        "list": "Seznam",
        "bmo": "Before Open",
        "amc": "After Close",
        "only_conf": "Pouze potvrzené a sledované firmy (BMO/AMC + odhad tržeb > $25M)",
        "search": "Filtrovat ticker...",
        "loading": "Stahování výsledků týdne...",
        "empty_e": "Pro zvolený týden a filtr nejsou k dispozici žádné potvrzené výsledky.",
        "no_fh_key": "Chybí `FINNHUB_API_KEY` ve Streamlit Secrets. Založ si bezplatný klíč na finnhub.io a přidej ho do Secrets.",
        "imp_all": "Vše (Low + Med + High)",
        "imp_hm": "Vysoký + Střední",
        "imp_h": "Pouze vysoký dopad",
        "ccy_lbl": "Měny (9 hlavních ekonomik)",
        "ai_btn": "AI souhrn týdne (jen ověřená data)",
        "ai_spin": "AI vyhodnocuje týden...",
        "ai_missing": "Chybí GROQ_API_KEY nebo vybraný model v Nastavení.",
    },
    "EN": {
        "title": "CALENDAR",
        "desc": "Weekly earnings grid & list and live macroeconomic calendar.",
        "reload": "Load / Refresh",
        "cache": "Earnings memory: {ts} (auto-refresh after 02:00 CET)",
        "tab_earn": "Earnings",
        "tab_macro": "Macro",
        "prev": "← Prev",
        "next": "Next →",
        "this_w": "This week",
        "prev_w": "Last week",
        "next_w": "Next week",
        "today": "Current week",
        "all": "All",
        "port": "My Portfolio",
        "wl": "My Watchlist",
        "grid": "Grid",
        "list": "List",
        "bmo": "Before Open",
        "amc": "After Close",
        "only_conf": "Confirmed & covered only (BMO/AMC + rev est > $25M)",
        "search": "Filter ticker...",
        "loading": "Loading weekly earnings...",
        "empty_e": "No confirmed earnings releases found for this week and filter.",
        "no_fh_key": "Missing `FINNHUB_API_KEY` in Streamlit Secrets. Get a free key at finnhub.io and add it to Secrets.",
        "imp_all": "All (Low + Med + High)",
        "imp_hm": "High + Medium",
        "imp_h": "High impact only",
        "ccy_lbl": "Currencies (9 major economies)",
        "ai_btn": "AI Weekly Summary (verified data only)",
        "ai_spin": "AI is summarizing the week...",
        "ai_missing": "Missing GROQ_API_KEY or selected model in Settings.",
    },
}
T = TEXTS.get(current_lang, TEXTS["CZ"])

# 9 hlavních měn (EUR zahrnuje Eurozónu + Německo stejně jako na velkých makro kalendářích)
CCY_TO_TV_COUNTRY = {
    "USD": "us",
    "EUR": "eu,de",
    "GBP": "gb",
    "JPY": "jp",
    "CAD": "ca",
    "AUD": "au",
    "CHF": "ch",
    "CNY": "cn",
    "NZD": "nz",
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
user_set = set(all_user_tickers)
saved_settings = app_data.get("settings", {})

finnhub_key = str(st.secrets.get("FINNHUB_API_KEY", "")).strip()
api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
model_provider = st.session_state.get("ai_provider", saved_settings.get("ai_provider", "Groq"))
selected_model = st.session_state.get("ai_model", saved_settings.get("ai_model", ""))

today_prg = datetime.now(ZoneInfo("Europe/Prague")).date()
default_offset = 1 if today_prg.weekday() >= 5 else 0
if "cal_week_offset" not in st.session_state:
    st.session_state.cal_week_offset = default_offset

c_hdr_l, c_hdr_r = st.columns([5.0, 1.4])
c_hdr_l.title(T["title"])
c_hdr_l.caption(T["desc"])

# --- HELPERS ---
CZ_WD = ["Po", "Út", "St", "Čt", "Pá", "So", "Ne"]
EN_WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
CZ_M = ["", "Led", "Úno", "Bře", "Dub", "Kvě", "Čvn", "Čvc", "Srp", "Zář", "Říj", "Lis", "Pro"]
EN_M = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_day_short(d_obj) -> str:
    if current_lang == "CZ":
        return f"{CZ_WD[d_obj.weekday()]} {d_obj.day}. {CZ_M[d_obj.month]}"
    return f"{EN_WD[d_obj.weekday()]} {EN_M[d_obj.month]} {d_obj.day}"


def fmt_money(val) -> str:
    if val is None:
        return ""
    try:
        n = float(val)
        if n <= 0:
            return ""
        if n >= 1e9:
            return f"${n / 1e9:.2f}B"
        if n >= 1e6:
            return f"${n / 1e6:.0f}M"
        return f"${n:,.0f}"
    except Exception:
        return ""


def is_otc_or_warrant(tkr: str) -> bool:
    if tkr in user_set:
        return False
    if "." in tkr or "-" in tkr:
        return True
    if len(tkr) == 5 and tkr.isalpha() and tkr[-1] in ("F", "Y", "W", "U", "R"):
        return True
    return False


# --- FINNHUB EARNINGS FETCHER ---
def fetch_finnhub_earnings(mon_str: str, sun_str: str) -> tuple[list[dict], str]:
    if not finnhub_key:
        return [], "NO_KEY"
    url = f"https://finnhub.io/api/v1/calendar/earnings?from={mon_str}&to={sun_str}&token={finnhub_key}"
    try:
        r = requests.get(url, headers={"User-Agent": random.choice(USER_AGENTS)}, timeout=12)
        if r.status_code != 200:
            return [], f"HTTP {r.status_code}"
        raw_list = r.json().get("earningsCalendar") or []
    except Exception as e:
        return [], str(e)

    items = []
    for row in raw_list:
        tkr = str(row.get("symbol") or "").strip().upper()
        d_iso = str(row.get("date") or "").strip()
        if not tkr or not d_iso or not (mon_str <= d_iso <= sun_str):
            continue
        if not re.fullmatch(r"[A-Z0-9]{1,5}", tkr) or is_otc_or_warrant(tkr):
            continue

        hr = str(row.get("hour") or "").strip().lower()
        confirmed_time = hr in ("bmo", "amc")
        sess = "BMO" if hr == "bmo" else "AMC"

        eps_est = row.get("epsEstimate")
        eps_act = row.get("epsActual")
        rev_est = row.get("revenueEstimate")
        rev_act = row.get("revenueActual")
        rev_num = float(rev_act or rev_est or 0.0)

        # Přísný filtr proti nepotvrzeným odhadům a micro-capům
        is_quality = bool(
            confirmed_time
            and (eps_est is not None or eps_act is not None)
            and rev_num >= 25_000_000
        )

        sort_rev = rev_num + (1e14 if tkr in user_set else 0.0)

        items.append(
            {
                "date": d_iso,
                "ticker": tkr,
                "session": sess,
                "eps_act": eps_act,
                "eps_est": eps_est,
                "rev_act": rev_act,
                "rev_est": rev_est,
                "is_quality": is_quality,
                "sort_rev": sort_rev,
            }
        )

    items.sort(key=lambda x: (x["date"], -x["sort_rev"], x["ticker"]))
    return items, ""


def get_week_earnings(mon_str: str, sun_str: str, force_refresh: bool = False) -> tuple[dict, str]:
    week_key = f"{mon_str}_{sun_str}"
    cycle_id = get_cycle_id()
    mem = load_memory()
    cached = mem.get("weeks", {}).get(week_key)

    cache_valid = bool(
        cached
        and cached.get("cycle_id") == cycle_id
        and cached.get("earnings")
        and "is_quality" in cached["earnings"][0]
    )
    if not force_refresh and cache_valid:
        return cached, ""

    earn_res, err = fetch_finnhub_earnings(mon_str, sun_str)
    bundle = {
        "cycle_id": cycle_id,
        "updated_at": datetime.now(ZoneInfo("Europe/Prague")).strftime("%d.%m.%Y %H:%M"),
        "earnings": earn_res,
    }
    if earn_res:
        mem.setdefault("weeks", {})[week_key] = bundle
        save_memory(mem, sync_git=force_refresh)
    return bundle, err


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
    week_data, fh_err = get_week_earnings(mon_str, sun_str, force_refresh=force_reload)

st.markdown(
    f'<div class="cal-cache-meta">{T["cache"].format(ts=week_data.get("updated_at", ""))}</div>',
    unsafe_allow_html=True,
)
st.markdown("---")

# --- TABS ---
tab_earn, tab_macro = st.tabs([T["tab_earn"], T["tab_macro"]])

# --- TAB 1: EARNINGS (FINNHUB) ---
with tab_earn:
    if fh_err == "NO_KEY":
        st.warning(T["no_fh_key"])
    elif fh_err:
        st.error(f"Finnhub API: {fh_err}")
    else:
        fc1, fc2, fc3 = st.columns([1.8, 1.2, 1.5])
        scope = fc1.radio("SCOPE", [T["all"], T["port"], T["wl"]], horizontal=True, label_visibility="collapsed")
        view_mode = fc2.radio("VIEW", [T["grid"], T["list"]], horizontal=True, label_visibility="collapsed")
        q_e = fc3.text_input("QE", placeholder=T["search"], label_visibility="collapsed").strip().lower()
        only_conf = st.checkbox(T["only_conf"], value=True)

        earn_rows = []
        for it in week_data.get("earnings", []):
            tk = it["ticker"]
            if only_conf and tk not in user_set and not it.get("is_quality", False):
                continue
            if scope == T["port"] and tk not in portfolio_tickers:
                continue
            if scope == T["wl"] and tk not in watchlist_tickers:
                continue
            if q_e and q_e not in tk.lower():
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
                        hi = "cal-tile-hi" if tk in user_set else ""
                        logo = f"https://assets.parqet.com/logos/symbol/{tk}?format=png"
                        eps_txt = (
                            f'EPS {x["eps_act"]:.2f}'
                            if x.get("eps_act") is not None
                            else (f'Est {x["eps_est"]:.2f}' if x.get("eps_est") is not None else "")
                        )
                        rev_txt = fmt_money(x.get("rev_act") or x.get("rev_est"))
                        out.append(
                            f'<div class="cal-tile {hi}">'
                            f'<img class="cal-tile-logo" src="{logo}" onerror="this.style.display=\'none\';" />'
                            f'<div class="cal-tile-tkr">{tk}</div>'
                            f'{f"<div class=\'cal-tile-eps\'>{eps_txt}</div>" if eps_txt else ""}'
                            f'{f"<div class=\'cal-tile-rev\'>{rev_txt}</div>" if rev_txt else ""}'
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
                st.markdown(f'<div class="cal-day-hdr">{fmt_day_short(d_obj)} · {len(by_d[d_iso])}</div>', unsafe_allow_html=True)
                rows = ['<div class="cal-group-box">']
                for x in by_d[d_iso][:50]:
                    tk = x["ticker"]
                    is_bmo = x.get("session") == "BMO"
                    sess_lbl = T["bmo"] if is_bmo else T["amc"]
                    s_cls = "cal-badge-bmo" if is_bmo else "cal-badge-amc"
                    wl_b = '<span class="cal-badge cal-badge-wl">PORTFOLIO</span>' if tk in portfolio_tickers else ('<span class="cal-badge cal-badge-wl">WATCHLIST</span>' if tk in watchlist_tickers else "")
                    eps_s = (
                        f'EPS {x["eps_act"]:.2f}'
                        if x.get("eps_act") is not None
                        else (f'EPS est. {x["eps_est"]:.2f}' if x.get("eps_est") is not None else "—")
                    )
                    rev_s = fmt_money(x.get("rev_act") or x.get("rev_est"))
                    rows.append(
                        f'<div class="cal-row">'
                        f'<div class="cal-left"><span class="cal-ticker">{tk}</span><span class="cal-badge {s_cls}">{sess_lbl}</span>{wl_b}</div>'
                        f'<div class="cal-right"><span>{eps_s}</span>{f"<span>{rev_s}</span>" if rev_s else ""}</div></div>'
                    )
                rows.append("</div>")
                st.markdown("".join(rows), unsafe_allow_html=True)

# --- TAB 2: MACRO (9 MAJOR CURRENCIES + IMPACT FILTER) ---
with tab_macro:
    mc1, mc2 = st.columns([1.6, 2.4])
    imp_choice = mc1.radio(
        "IMP",
        [T["imp_all"], T["imp_hm"], T["imp_h"]],
        horizontal=True,
        label_visibility="collapsed",
    )
    sel_ccys = mc2.multiselect(
        T["ccy_lbl"],
        list(CCY_TO_TV_COUNTRY.keys()),
        default=list(CCY_TO_TV_COUNTRY.keys()),
        label_visibility="collapsed",
    )

    if imp_choice == T["imp_h"]:
        tv_imp = "1"
    elif imp_choice == T["imp_hm"]:
        tv_imp = "0,1"
    else:
        tv_imp = "-1,0,1"

    chosen_ccys = sel_ccys if sel_ccys else list(CCY_TO_TV_COUNTRY.keys())
    country_str = ",".join(CCY_TO_TV_COUNTRY[c] for c in chosen_ccys)
    tv_locale = "cs" if current_lang == "CZ" else "en"
    tv_config = json.dumps(
        {
            "colorTheme": "dark",
            "isTransparent": True,
            "width": "100%",
            "height": 740,
            "locale": tv_locale,
            "importanceFilter": tv_imp,
            "countryFilter": country_str,
        }
    )
    tv_html = f"""
    <div class="tradingview-widget-container" style="background:#0D0F12; border:1px solid #232730; border-radius:8px; overflow:hidden;">
      <div class="tradingview-widget-container__widget"></div>
      <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-events.js" async>
      {tv_config}
      </script>
    </div>
    """
    components.html(tv_html, height=760, scrolling=False)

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
                    "my_portfolio_watchlist": [e for e in week_data.get("earnings", []) if e["ticker"] in user_set],
                    "top_earnings_by_revenue": [e for e in week_data.get("earnings", []) if e.get("is_quality", False)][:25],
                },
                ensure_ascii=False,
            )
            prompt = f"Shrň POUZE ověřené výsledky firem z JSONu pro týden {mon_str}..{sun_str}. Nic si nevymýšlej.\n{ctx}"
            try:
                res = call_llm(prompt)
                if res:
                    with st.container(border=True):
                        st.markdown(res)
            except Exception as e:
                st.error(f"AI Error: {e}")