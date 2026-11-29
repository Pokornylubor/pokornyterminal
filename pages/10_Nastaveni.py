import streamlit as st
import os
import sys
import json
import subprocess
from openai import OpenAI

# --- INITIAL SETUP ---
st.set_page_config(page_title="POKORNY TERMINAL | SETTINGS", layout="wide", initial_sidebar_state="collapsed")

aktualni_slozka = os.path.dirname(os.path.abspath(__file__))
hlavni_slozka = os.path.dirname(aktualni_slozka) if os.path.basename(aktualni_slozka) == "pages" else aktualni_slozka
sys.path.append(hlavni_slozka)

import menu
menu.vykresli_menu()

if "lang" not in st.session_state:
    st.session_state["lang"] = "CZ"

current_lang = st.session_state.get("lang", "CZ")
WATCHLIST_FILE = os.path.join(hlavni_slozka, "watchlist.json")

def load_watchlist_data():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_settings_to_json(lang, provider, model):
    data = load_watchlist_data()
    
    if "settings" not in data:
        data["settings"] = {}
        
    data["settings"]["lang"] = lang
    data["settings"]["ai_provider"] = provider
    data["settings"]["ai_model"] = model
    
    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
        
    try:
        if "GITHUB_TOKEN" in st.secrets:
            token = st.secrets["GITHUB_TOKEN"]
            owner = st.secrets["GITHUB_OWNER"]
            repo = st.secrets["GITHUB_REPO"]
            remote_url = f"https://{owner}:{token}@github.com/{owner}/{repo}.git"
            
            subprocess.run(["git", "config", "--global", "user.email", "bot@pokornyterminal.cz"], capture_output=True)
            subprocess.run(["git", "config", "--global", "user.name", "Terminal Bot"], capture_output=True)
            subprocess.run(["git", "add", WATCHLIST_FILE], capture_output=True)
            subprocess.run(["git", "commit", "-m", "Automatická úprava globálního nastavení (Jazyk, AI)"], capture_output=True)
            subprocess.run(["git", "pull", "--rebase", remote_url, "main"], capture_output=True)
            push_res = subprocess.run(["git", "push", remote_url, "HEAD:main"], capture_output=True, text=True)
            
            if push_res.returncode != 0:
                st.error(f"Chyba synchronizace s GitHubem: {push_res.stderr}")
                return False
        return True
    except Exception as e:
        st.error(f"Kritická chyba spojení: {e}")
        return False

# --- DICTIONARY ---
t = {
    "CZ": {
        "title": "GLOBÁLNÍ NASTAVENÍ",
        "desc": "SPRÁVA ROZHRANÍ A INFRASTRUKTURY TERMINÁLU.",
        "ui_h": "Uživatelské rozhraní",
        "lang_lbl": "Jazyk aplikace (Language):",
        "ai_h": "Umělá inteligence",
        "ai_desc": "Propojení aplikace s LLM servery pro datovou analýzu.",
        "api_lbl": "Dočasný API Klíč:",
        "api_ok": "API Klíč je bezpečně načten z tajného trezoru Streamlit Cloud.",
        "api_err": "Neplatný klíč nebo výpadek API.",
        "prov_lbl": "Poskytovatel:",
        "mod_lbl": "Výchozí model:",
        "save_btn": "Uložit veškeré nastavení a synchronizovat na GitHub",
        "saving_spin": "Ukládám a synchronizuji s GitHubem...",
        "saved_msg": "Globální konfigurace (jazyk, modely) bezpečně uložena.",
        "no_models": "Klíč nenalezen. Vložte GROQ_API_KEY do Streamlit Secrets.",
    },
    "EN": {
        "title": "GLOBAL SETTINGS",
        "desc": "TERMINAL INTERFACE AND INFRASTRUCTURE MANAGEMENT.",
        "ui_h": "User Interface",
        "lang_lbl": "App Language:",
        "ai_h": "Artificial Intelligence",
        "ai_desc": "Connection to LLM servers for data analysis.",
        "api_lbl": "Temporary API Key:",
        "api_ok": "API Key is securely loaded from Streamlit Cloud Secrets.",
        "api_err": "Invalid API key or service outage.",
        "prov_lbl": "Provider:",
        "mod_lbl": "Default Model:",
        "save_btn": "Save All Settings & Sync to GitHub",
        "saving_spin": "Saving and syncing to GitHub...",
        "saved_msg": "Global configuration (language, models) safely saved.",
        "no_models": "Key not found. Add GROQ_API_KEY to Streamlit Secrets.",
    }
}
_ = t.get(current_lang, t["CZ"])

st.title(_["title"])
st.caption(_["desc"])
st.markdown("---")

@st.cache_data(ttl=300)
def fetch_available_models(api_klic, provider):
    if not api_klic:
        return []
    try:
        if provider == "Groq":
            client = OpenAI(api_key=api_klic, base_url="https://api.groq.com/openai/v1")
            models = client.models.list().data
            skip = ("whisper", "tool-use", "tts", "guard", "orpheus")
            llm_models = [m.id for m in models if not any(s in m.id.lower() for s in skip)]
            return sorted(llm_models, reverse=True)
        else:
            return ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
    except Exception:
        return []

col1, col2 = st.columns(2, gap="large")

with col1:
    with st.container(border=True):
        st.markdown(f"#### {_['ui_h']}")
        new_lang = st.radio(_["lang_lbl"], ["CZ", "EN"], index=0 if current_lang == "CZ" else 1, horizontal=True)
        
        if new_lang != current_lang:
            st.session_state["lang"] = new_lang
            st.rerun()

with col2:
    with st.container(border=True):
        st.markdown(f"#### {_['ai_h']}")
        st.caption(_["ai_desc"])
        
        app_data = load_watchlist_data()
        saved_settings = app_data.get("settings", {})
        
        if "ai_provider" not in st.session_state:
            st.session_state.ai_provider = saved_settings.get("ai_provider", "Groq")
        if "ai_model" not in st.session_state:
            st.session_state.ai_model = saved_settings.get("ai_model", "")

        has_secret = "GROQ_API_KEY" in st.secrets
        if has_secret:
            st.success(_["api_ok"])
            temp_api = st.secrets["GROQ_API_KEY"]
        else:
            temp_api = st.text_input(_["api_lbl"], type="password", placeholder="gsk_...", help="Pouze pro tuto relaci. Pro trvalé uložení vložte GROQ_API_KEY do Secrets.")
            
        temp_prov = st.selectbox(_["prov_lbl"], ["Groq", "OpenAI"], index=0 if st.session_state.ai_provider == "Groq" else 1)
        
        models = fetch_available_models(temp_api, temp_prov)
        temp_model = None
        
        if temp_api:
            if models:
                idx = models.index(st.session_state.ai_model) if st.session_state.ai_model in models else 0
                temp_model = st.selectbox(_["mod_lbl"], models, index=idx)
            else:
                st.error(_["api_err"])
        else:
            st.warning(_["no_models"])
            
        if st.button(_["save_btn"], type="primary", use_container_width=True):
            with st.spinner(_["saving_spin"]):
                st.session_state.ai_provider = temp_prov
                if temp_model:
                    st.session_state.ai_model = temp_model
                
                success = save_settings_to_json(st.session_state.get("lang", "CZ"), temp_prov, temp_model or "")
                if success:
                    st.success(_["saved_msg"])