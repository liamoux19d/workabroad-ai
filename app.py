import io
import re
import time
import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS
from supabase import create_client, Client

st.set_page_config(page_title="WorkAbroad AI", page_icon="🌍", layout="centered", initial_sidebar_state="collapsed")

if "theme" not in st.session_state:
    st.session_state.theme = "dark"
if "user" not in st.session_state:
    st.session_state.user = None
if "carnet_local" not in st.session_state:
    st.session_state.carnet_local = []
if "messages" not in st.session_state:
    st.session_state.messages = []

if st.session_state.theme == "light":
    st.markdown(
        """
        <style>
        #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background-color: #F8FAFC !important; color: #0F172A !important;}
        .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp li {color: #0F172A !important;}
        [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stChatMessage"], [data-testid="stPopoverBody"] {background-color: #FFFFFF !important; border-color: #E2E8F0 !important;}
        input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"] > div {background-color: #FFFFFF !important; color: #0F172A !important; border-color: #CBD5E1 !important;}
        button[kind="secondary"] {background-color: #FFFFFF !important; color: #0F172A !important; border: 1px solid #CBD5E1 !important;}
        button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
        </style>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown("<style>#MainMenu, [data-testid='stToolbarActions'], footer {visibility: hidden;}</style>", unsafe_allow_html=True)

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

def demander_gemini(contenu, instruction_systeme=None):
    config = types.GenerateContentConfig(system_instruction=instruction_systeme) if instruction_systeme else None
    for tentative in range(2):
        try:
            rep = client.models.generate_content(model="gemini-3.5-flash-lite", contents=contenu, config=config)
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
                supabase.table("carnet").insert({"user_id": uid, "categorie": item["categorie"], "contenu": item["contenu"]}).execute()
            except Exception:
                pass
        st.session_state.carnet_local = []

def sauvegarder_dans_carnet(categorie, contenu):
    if st.session_state.user is not None:
        try:
            supabase.table("carnet").insert({"user_id": st.session_state.user.id, "categorie": categorie, "contenu": contenu}).execute()
            return
        except Exception:
            pass
    st.session_state.carnet_local.insert(0, {"categorie": categorie, "contenu": contenu})

def charger_carnet():
    if st.session_state.user is not None:
        try:
            res = supabase.table("carnet").select("*").eq("user_id", st.session_state.user.id).order("id", desc=True).execute()
            return res.data or []
        except Exception:
            return st.session_state.carnet_local
    return st.session_state.carnet_local

# --- EN-TÊTE + MENU TROIS POINTS ---
col_title, col_menu = st.columns([5.2, 0.8])
with col_title:
    st.title("🌍 WorkAbroad AI")
with col_menu:
    st.write("")
    with st.popover("⋮", use_container_width=True):
        st.markdown("**🎨 Apparence**")
        is_light = st.toggle("☀️ Mode Clair" if st.session_state.theme == "light" else "🌙 Mode Sombre", value=(st.session_state.theme == "light"))
        nouveau_theme = "light" if is_light else "dark"
        if nouveau_theme != st.session_state.theme:
            st.session_state.theme = nouveau_theme
            st.rerun()

        st.divider()
        st.markdown("**👤 Mon Compte**")
        if st.session_state.user is not None:
            st.caption(f"Connecté : **{st.session_state.user.email}**")
            if st.button("🚪 Se déconnecter", use_container_width=True):
                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass
                st.session_state.user = None
                st.rerun()
        else:
            st.caption("Connecte-toi pour sauvegarder ton carnet à vie.")
            tab_in, tab_up = st.tabs(["Connexion", "Inscription"])
            with tab_in:
                with st.form("menu_login"):
                    email_in = st.text_input("Email", placeholder="prenom@exemple.com")
                    pwd_in = st.text_input("Mot de passe", type="password")
                    if st.form_submit_button("Se connecter", type="primary", use_container_width=True):
                        try:
                            res = supabase.auth.sign_in_with_password({"email": email_in.strip(), "password": pwd_in})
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
                                res = supabase.auth.sign_up({"email": email_up.strip(), "password": pwd_up})
                                if res.user:
                                    st.session_state.user = res.user
                                    synchroniser_carnet_invite(res.user.id)
                                    st.rerun()
                            except Exception as e:
                                st.error(f"Erreur : {e}")

# --- RÉGLAGES ---
with st.expander("⚙️ Configurer mon pays, poste & canal", expanded=True):
    col_p1, col_p2, col_p3 = st.columns(3)
    with col_p1:
        pays = st.selectbox("Pays cible", list(ACCENTS_PAYS.keys()))
    with col_p2:
        poste = st.text_input("Ton poste / secteur", value="Ingénieur / Tech", placeholder="Ex: Finance, Marketing...")
    with col_p3:
        canal = st.selectbox("Canal", ["Oral / Réunion", "Slack / Teams", "Email professionnel"])

statut_compte = f"Connecté (**{st.session_state.user.email}**)" if st.session_state.user else "Mode essai libre • *Connecte-toi via `⋮` en haut pour synchroniser ton carnet*"
st.caption(f"{statut_compte} • **{pays}** • **{poste}** ({canal})")

entrees_carnet = charger_carnet()
tab1, tab2, tab3, tab4 = st.tabs(["🎯 Kit Terrain", "💬 Simulateur", "🧠 Traducteur", f"📓 Carnet ({len(entrees_carnet)})"])

# --- ONGLET 1 : KIT TERRAIN ---
with tab1:
    st.write("**Besoin d'inspiration pour tester ?** Clique sur un scénario :")
    c1, c2, c3 = st.columns(3)
    if c1.button("📊 Point avec mon manager", use_container_width=True):
        st.session_state.situation_input = "Faire un point d'avancement hebdomadaire avec mon manager et signaler un léger retard."
    if c2.button("🤝 Première réunion client", use_container_width=True):
        st.session_state.situation_input = "Me présenter lors d'un premier appel client et poser des questions sur leurs besoins."
    if c3.button("💰 Négocier un délai", use_container_width=True):
        st.session_state.situation_input = "Expliquer poliment que la deadline est trop courte et proposer un nouveau planning."

    situation = st.text_area("Ou décris ta situation précise :", value=st.session_state.get("situation_input", ""), placeholder="Ex: Entretien technique, présentation devant l'équipe...", height=90)

    if st.button("Générer mon kit terrain", type="primary", use_container_width=True):
        if not poste or not situation:
            st.warning("Renseigne ton poste en haut et décris ta situation.")
        else:
            with st.spinner("Analyse des codes locaux en cours..."):
                prompt_kit = f"Tu es un coach expert en anglais professionnel pour expatriés. Pays : {pays} | Poste : {poste} | Canal : {canal} | Situation : {situation}. Donne uniquement : 1. 5 mots-clés ou expressions idiomatiques indispensables (adaptés au canal '{canal}'). 2. Pour chaque expression : traduction réelle, quand l'utiliser, et un exemple concret en anglais entre guillemets doubles \"...\". 3. L'erreur culturelle n°1 à éviter dans ce pays."
                resultat = demander_gemini(prompt_kit)
                if resultat:
                    st.session_state.dernier_kit = resultat
                    sauvegarder_dans_carnet(f"🎯 Kit Terrain ({pays} - {situation[:40]}...)", resultat)
                    st.rerun()
                else:
                    st.error("⏳ Le serveur IA est momentanément surchargé. Réessaie dans quelques secondes !")

    if "dernier_kit" in st.session_state:
        st.markdown(st.session_state.dernier_kit)
        phrases_kit = extraire_phrases_anglaises(st.session_state.dernier_kit, max_phrases=3)
        if phrases_kit:
            st.divider()
            st.subheader(f"🔊 Écouter les phrases clés ({pays})")
            for phrase in phrases_kit:
                st.caption(f"🗣️ *« {phrase} »*")
                audio_fp = generer_audio(phrase, pays)
                if audio_fp:
                    st.audio(audio_fp, format="audio/mp3")

# --- ONGLET 2 : SIMULATEUR ---
with tab2:
    interlocuteur = st.selectbox("Ton interlocuteur :", ["Un manager direct et pressé", "Un recruteur en entretien d'embauche", "Un client exigeant", "Un collègue lors d'un point d'équipe"])
    col_start, col_bilan, col_reset = st.columns(3)
    with col_start:
        lancer_scenario = st.button("🎬 Démarrer", use_container_width=True)
    with col_bilan:
        demander_bilan = st.button("🏁 Bilan", use_container_width=True)
    with col_reset:
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state.messages = []
            st.session_state.pop("bilan_session", None)
            st.session_state.pop("last_audio_bytes", None)
            st.rerun()

    if lancer_scenario:
        with st.spinner("Ton interlocuteur démarre la réunion..."):
            prompt_ouverture = f"Tu joues le rôle de : {interlocuteur} dans le secteur '{poste}' en {pays} (contexte : {canal}). Lance directement la conversation en anglais (2 à 3 phrases naturelles et réalistes du pays) en posant une première question concrète à l'utilisateur. N'ajoute pas de traduction française, reste 100% dans ton personnage."
            ouverture = demander_gemini(prompt_ouverture)
            if ouverture:
                st.session_state.messages = [{"role": "assistant", "content": ouverture}]
                st.session_state.pop("bilan_session", None)
                st.rerun()
            else:
                st.error("⏳ Micro-coupure Google. Clique à nouveau sur Démarrer !")

    chat_box = st.container(height=360)
    with chat_box:
        if not st.session_state.messages:
            st.info(f"Appuie sur **🎬 Démarrer** pour que **{interlocuteur.lower()}** lance l'échange, ou écris/parle directement ci-dessous.")
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if st.session_state.messages and st.session_state.messages[-1]["role"] == "assistant":
        if st.button(f"🔊 Écouter la réplique ({pays})"):
            replique_anglaise = st.session_state.messages[-1]["content"].split("---")[0].strip()
            audio_chat = generer_audio(replique_anglaise, pays)
            if audio_chat:
                st.audio(audio_chat, format="audio/mp3")

    if demander_bilan:
        if len(st.session_state.messages) < 2:
            st.warning("Échange au moins 1 ou 2 messages avant de générer ton bilan !")
        else:
            with st.spinner("Rédaction de ton bilan personnalisé..."):
                historique_bilan = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in st.session_state.messages])
                prompt_bilan = f"Analyse cette simulation professionnelle en anglais ({pays}, secteur : {poste}, interlocuteur : {interlocuteur}). Conversation :\n{historique_bilan}\nFais un bilan structuré en français : 1. Note globale sur 20. 2. Tes 2 points forts. 3. Les 2 réflexes à corriger. 4. 3 expressions natives à placer."
                res_bilan = demander_gemini(prompt_bilan)
                if res_bilan:
                    st.session_state.bilan_session = res_bilan
                    sauvegarder_dans_carnet(f"🏁 Bilan Simulateur ({interlocuteur} - {pays})", res_bilan)
                    st.rerun()

    if "bilan_session" in st.session_state:
        with st.container(border=True):
            st.subheader("📋 Bilan de ton entraînement")
            st.markdown(st.session_state.bilan_session)

    audio_utilisateur = st.audio_input("🎙️ Ou réponds à l'oral avec ton micro :")
    user_msg = st.chat_input("Ou écris ta réponse en anglais ici...")

    nouveau_message_contenu = None
    contenu_api = None

    if audio_utilisateur is not None:
        audio_bytes = audio_utilisateur.getvalue()
        if audio_bytes != st.session_state.get("last_
