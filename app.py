import io
import re
import time
import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS
from supabase import create_client, Client

st.set_page_config(
    page_title="WorkAbroad AI",
    page_icon="🌍",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# --- INITIALISATION DES ÉTATS ---
if "theme" not in st.session_state:
    st.session_state.theme = "dark"
if "user" not in st.session_state:
    st.session_state.user = None
if "carnet_local" not in st.session_state:
    st.session_state.carnet_local = []
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- STYLES DYNAMIQUES (DARK / LIGHT MODE + INTERFACE ÉPURÉE) ---
if st.session_state.theme == "light":
    st.markdown(
        """
        <style>
        #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            background-color: #F8FAFC !important;
            color: #0F172A !important;
        }
        .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp li {
            color: #0F172A !important;
        }
        [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stChatMessage"], [data-testid="stPopoverBody"] {
            background-color: #FFFFFF !important;
            border-color: #E2E8F0 !important;
        }
        input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"] > div {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border-color: #CBD5E1 !important;
        }
        button[kind="secondary"] {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border: 1px solid #CBD5E1 !important;
        }
        button[kind="secondary"]:hover {
            border-color: #FF4B4B !important;
            color: #FF4B4B !important;
        }
        button[kind="primary"] p, button[kind="primary"] span {
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <style>
        #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
        </style>
        """,
        unsafe_allow_html=True,
    )

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


@st.cache_resource
def init_supabase() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


supabase = init_supabase()

ACCENTS_PAYS = {
    "États-Unis 🇺🇸": "com",
    "Royaume-Uni 🇬🇧": "co.uk",
    "Australie 🇦🇺": "com.au",
    "Canada 🇨🇦": "ca",
    "Irlande 🇮🇪": "ie",
}


# ==========================================
# FONCTIONS UTILITAIRES & BASE DE DONNÉES
# ==========================================
def demander_gemini(contenu, instruction_systeme=None):
    config = (
        types.GenerateContentConfig(system_instruction=instruction_systeme)
        if instruction_systeme
        else None
    )
    for tentative in range(2):
        try:
            rep = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=contenu,
                config=config,
            )
            return rep.text
        except Exception:
            if tentative == 0:
                time.sleep(1.5)
            else:
                return None


def generer_audio(texte_anglais, pays_choisi):
    try:
        tld = ACCENTS_PAYS.get(pays_choisi, "com")
        tts = gTTS(text=texte_anglais, lang="en", tld=tld)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp
    except Exception:
        return None


def extraire_phrases_anglaises(texte, max_phrases=3):
    phrases = re.findall(r'"([A-Za-z][^"]{8,180})"', texte)
    uniques = []
    for p in phrases:
        if p not in uniques:
            uniques.append(p)
        if len(uniques) >= max_phrases:
            break
    return uniques


def synchroniser_carnet_invite(uid):
    if st.session_state.carnet_local:
        for item in reversed(st.session_state.carnet_local):
            try:
                supabase.table("carnet").insert({
                    "user_id": uid,
                    "categorie": item["categorie"],
                    "contenu": item["contenu"],
                }).execute()
            except Exception:
                pass
        st.session_state.carnet_local = []


def sauvegarder_dans_carnet(categorie, contenu):
    if st.session_state.user is not None:
        try:
            supabase.table("carnet").insert({
                "user_id": st.session_state.user.id,
                "categorie": categorie,
                "contenu": contenu,
            }).execute()
            return
        except Exception:
            pass
    st.session_state.carnet_local.insert(0, {
        "categorie": categorie,
        "contenu": contenu,
    })


def charger_carnet():
    if st.session_state.user is not None:
        try:
            res = (
                supabase.table("carnet")
                .select("*")
                .eq("user_id", st.session_state.user.id)
                .order("id", desc=True)
                .execute()
            )
            return res.data or []
        except Exception:
            return st.session_state.carnet_local
    return st.session_state.carnet_local


# ==========================================
# EN-TÊTE + MENU TROIS POINTS (THÈME & COMPTE)
# ==========================================
col_title, col_menu = st.columns([5.2, 0.8])
with col_title:
    st.title("🌍 WorkAbroad AI")
with col_menu:
    st.write("")
    with st.popover("⋮", use_container_width=True):
        st.markdown("**🎨 Apparence**")
        is_light = st.toggle(
            "☀️ Mode Clair" if st.session_state.theme == "light" else "🌙 Mode Sombre",
            value=(st.session_state.theme == "light"),
        )
        nouveau_theme = "light" if is_light else "dark"
        if nouveau_theme != st.session_state.theme:
            st.session_state.theme = nouveau_theme
            st.rerun()

        st.divider()
        st.markdown("**👤 Mon Compte**")

        if st.session_state.user is not None:
            st.caption(f"Connecté : **{st.session_state.user.email}**")
            st.caption("Carnet synchronisé à vie sur tous tes appareils.")
            if st.button("🚪 Se déconnecter", use_container_width=True):
                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass
                st.session_state.user = None
                st.rerun()
        else:
            st.caption("Connecte-toi pour sauvegarder ton carnet sur Mac & iPhone.")
            tab_in, tab_up = st.tabs(["Connexion", "Inscription"])

            with tab_in:
                with st.form("menu_login"):
                    email_in = st.text_input("Email", placeholder="prenom@exemple.com")
                    pwd_in = st.text_input("Mot de passe", type="password")
                    if st.form_submit_button("Se connecter", type="primary", use_container_width=True):
                        try:
                            res = supabase.auth.sign_in_with_password({
                                "email": email_in.strip(),
                                "password": pwd_in,
                            })
                            if res.user:
                                st.session_state.user = res.user
                                synchroniser_carnet_invite(res.user.id)
                                st.rerun()
                        except Exception:
                            st.error("Identifiants incorrects.")

            with tab_up:
                with st.form("menu_signup"):
                    email_up = st.text_input("Email", placeholder="prenom@exemple.com")
                    pwd_up = st.text_input("Mot de passe (6 car. min)", type="password")
                    if st.form_submit_button("Créer mon compte", type="primary", use_container_width=True):
                        if not email_up or len(pwd_up) < 6:
                            st.warning("Email valide + 6 caractères min.")
                        else:
                            try:
                                res = supabase.auth.sign_up({
                                    "email": email_up.strip(),
                                    "password": pwd_up,
                                })
                                if res.user:
                                    st.session_state.user = res.user
                                    synchroniser_carnet_invite(res.user.id)
                                    st.rerun()
                            except Exception as e:
                                st.error(f"Erreur : {e}")

# --- RÉGLAGES ACCESSIBLES SUR TÉLÉPHONE & ORDI ---
with st.expander("⚙️ Configurer mon pays, poste & canal", expanded=True):
    col_p1, col_p2, col_p3 = st.columns(3)
    with col_p1:
        pays = st.selectbox("Pays cible", list(ACCENTS_PAYS.keys()))
    with col_p2:
        poste = st.text_input(
