import io
import re
import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS
from supabase import create_client, Client

st.set_page_config(page_title="WorkAbroad AI", page_icon="🌍", layout="centered", initial_sidebar_state="expanded")

defaults = {
    "theme": "dark", "user": None, "carnet_local": [], "chat_ia": [],
    "messages": [], "mode_vue": "💬 Chat IA", "temp_chat": False,
    "pays": "États-Unis 🇺🇸", "poste": "Ingénieur / Tech", "canal": "Oral / Réunion"
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

if st.session_state.theme == "light":
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stBottom"], [data-testid="stBottom"] > div {background-color: #FFFFFF !important; color: #0F172A !important;}
    [data-testid="stSidebar"] {background-color: #F8FAFC !important; border-right: 1px solid #E2E8F0 !important;}
    .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp li {color: #0F172A !important;}
    [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stChatMessage"], [data-testid="stPopoverBody"], [data-testid="stAudioInput"] > div {background-color: #F8FAFC !important; border: 1px solid #E2E8F0 !important; border-radius: 14px !important;}
    [data-testid="stChatInput"], [data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea {background-color: #F8FAFC !important; color: #0F172A !important; border-color: #CBD5E1 !important;}
    input, textarea, select, [data-baseweb="select"] > div, [data-baseweb="input"] > div {background-color: #FFFFFF !important; color: #0F172A !important; border-color: #CBD5E1 !important; border-radius: 12px !important;}
    button[kind="secondary"] {background-color: #FFFFFF !important; color: #1E293B !important; border: 1px solid #E2E8F0 !important; border-radius: 20px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 20px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
    [data-testid="stChatMessageAvatarUser"] {background-color: #E2E8F0 !important; color: #0F172A !important;}
    [data-testid="stChatMessageAvatarAssistant"] {background-color: #2563EB !important; color: #FFFFFF !important;}
    </style>""", unsafe_allow_html=True)
else:
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stBottom"], [data-testid="stBottom"] > div {background-color: #0D1117 !important; color: #F1F5F9 !important;}
    [data-testid="stSidebar"] {background-color: #161B22 !important; border-right: 1px solid #21262D !important;}
    [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stChatMessage"], [data-testid="stPopoverBody"], [data-testid="stAudioInput"] > div {background-color: #161B22 !important; border-color: #30363D !important; border-radius: 14px !important;}
    [data-testid="stChatInput"], [data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea {background-color: #161B22 !important; color: #F1F5F9 !important; border-color: #30363D !important;}
    input, textarea, select, [data-baseweb="select"] > div, [data-baseweb="input"] > div {background-color: #161B22 !important; color: #F1F5F9 !important; border-color: #30363D !important; border-radius: 12px !important;}
    button[kind="secondary"] {background-color: #161B22 !important; color: #E2E8F0 !important; border: 1px solid #30363D !important; border-radius: 20px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 20px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
    [data-testid="stChatMessageAvatarUser"] {background-color: #1E293B !important; color: #F8FAFC !important;}
    [data-testid="stChatMessageAvatarAssistant"] {background-color: #2563EB !important; color: #FFFFFF !important;}
    </style>""", unsafe_allow_html=True)

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

@st.cache_resource
def init_supabase() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

supabase = init_supabase()
ACCENTS = {"États-Unis 🇺🇸": "com", "Royaume-Uni 🇬🇧": "co.uk", "Australie 🇦🇺": "com.au", "Canada 🇨🇦": "ca", "Irlande 🇮🇪": "ie"}

def demander_gemini(contenu, sys_inst=None):
    cfg = types.GenerateContentConfig(system_instruction=sys_inst) if sys_inst else None
    derniere_err = ""
    for modele in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"]:
        try:
            rep = client.models.generate_content(model=modele, contents=contenu, config=cfg)
            if rep and rep.text:
                return rep.text, None
        except Exception as e:
            derniere_err = str(e)
    return None, derniere_err

def generer_audio(texte, pays):
    try:
        tts = gTTS(text=texte, lang="en", tld=ACCENTS.get(pays, "com"))
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp
    except Exception:
        return None

def extraire_phrases(texte):
    res = []
    for p in re.findall(r'"([A-Za-z][^"]{8,180})"', texte):
        if p not in res:
            res.append(p)
        if len(res) == 3:
            break
    return res

def sync_carnet(uid):
    for item in reversed(st.session_state.carnet_local):
        try:
            supabase.table("carnet").insert({"user_id": uid, "categorie": item["categorie"], "contenu": item["contenu"]}).execute()
        except Exception:
            pass
    st.session_state.carnet_local = []

def sauver_carnet(cat, txt):
    if st.session_state.temp_chat:
        return
    if st.session_state.user:
        try:
            supabase.table("carnet").insert({"user_id": st.session_state.user.id, "categorie": cat, "contenu": txt}).execute()
            return
        except Exception:
            pass
    st.session_state.carnet_local.insert(0, {"categorie": cat, "contenu": txt})

def lire_carnet():
    if st.session_state.user:
        try:
            return supabase.table("carnet").select("*").eq("user_id", st.session_state.user.id).order("id", desc=True).execute().data or []
        except Exception:
            pass
    return st.session_state.carnet_local
notes = lire_carnet()

with st.sidebar:
    if st.button("✏️ Nouveau chat", type="primary", use_container_width=True):
        st.session_state.chat_ia = []
        st.session_state.mode_vue = "💬 Chat IA"
        st.rerun()

    recherche_side = st.text_input("🔍 Rechercher", placeholder="Filtrer mon carnet...", label_visibility="collapsed")

    st.markdown("**🧭 Explorer**")
    for outil in ["💬 Chat IA", "🎯 Kit Terrain", "🎙️ Simulateur Vocal", "🧠 Traducteur", f"📚 Bibliothèque ({len(notes)})"]:
        if st.button(outil, use_container_width=True):
            st.session_state.mode_vue = outil.split(" (")[0]
            st.rerun()

    st.divider()
    st.markdown("**⚙️ Personnaliser**")
    st.session_state.pays = st.selectbox("Pays cible", list(ACCENTS.keys()), index=list(ACCENTS.keys()).index(st.session_state.pays))
    st.session_state.poste = st.text_input("Poste / secteur", value=st.session_state.poste)
    st.session_state.canal = st.selectbox("Canal", ["Oral / Réunion", "Slack / Teams", "Email professionnel"], index=["Oral / Réunion", "Slack / Teams", "Email professionnel"].index(st.session_state.canal))

    clair = st.toggle("☀️ Mode Clair" if st.session_state.theme == "light" else "🌙 Mode Sombre", value=(st.session_state.theme == "light"))
    if ("light" if clair else "dark") != st.session_state.theme:
        st.session_state.theme = "light" if clair else "dark"
        st.rerun()

    if notes:
        st.divider()
        st.markdown("**🕒 Récents**")
        notes_filtrees = [n for n in notes if not recherche_side or recherche_side.lower() in n["categorie"].lower() or recherche_side.lower() in n["contenu"].lower()]
        for n in notes_filtrees[:5]:
            st.caption(f"• {n['categorie'][:34]}")

pays, poste, canal = st.session_state.pays, st.session_state.poste, st.session_state.canal

top_l, top_temp, top_acc = st.columns([4.4, 1.8, 0.8])
with top_l:
    st.caption(f"🌍 **{pays}** • {poste}")
with top_temp:
    st.session_state.temp_chat = st.toggle("⏳ Temporaire", value=st.session_state.temp_chat, help="Rien n'est enregistré dans le Carnet")
with top_acc:
    with st.popover("⋮", use_container_width=True):
        if st.session_state.user:
            st.caption(f"**{st.session_state.user.email}**")
            if st.button("🚪 Déconnexion", use_container_width=True):
                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass
                st.session_state.user = None
                st.rerun()
        else:
            st.caption("Sauvegarde ton carnet à vie")
            t_in, t_up = st.tabs(["Connexion", "Inscription"])
            with t_in:
                with st.form("login"):
                    em = st.text_input("Email")
                    pw = st.text_input("Mot de passe", type="password")
                    if st.form_submit_button("Se connecter", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_in_with_password({"email": em.strip(), "password": pw})
                            if r.user:
                                st.session_state.user = r.user
                                sync_carnet(r.user.id)
                                st.rerun()
                        except Exception:
                            st.error("Identifiants incorrects.")
            with t_up:
                with st.form("signup"):
                    em2 = st.text_input("Email")
                    pw2 = st.text_input("Mot de passe (6 car.)", type="password")
                    if st.form_submit_button("Créer", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_up({"email": em2.strip(), "password": pw2})
                            if r.user:
                                st.session_state.user = r.user
                                sync_carnet(r.user.id)
                                st.rerun()
                        except Exception as e:
                            st.error(f"Erreur : {e}")

vue = st.session_state.mode_vue

if vue == "💬 Chat IA":
    if not st.session_state.chat_ia:
        st.markdown("<div style='height:4vh'></div>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; font-size:3rem; font-weight:800; letter-spacing:-0.03em; margin-bottom:0.2rem;'>🌍 WorkAbroad AI</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; opacity:0.7; font-size:1.05rem; margin-bottom:1.5rem;'>Comment puis-je t'aider au travail aujourd'hui ?</p>", unsafe_allow_html=True)

        p1, p2, p3, p4 = st.columns(4)
        if p1.button("🎯 Kit Terrain", use_container_width=True):
            st.session_state.mode_vue = "🎯 Kit Terrain"
            st.rerun()
        if p2.button("🎙️ Simulateur", use_container_width=True):
            st.session_state.mode_vue = "🎙️ Simulateur Vocal"
            st.rerun()
        if p3.button("🧠 Traducteur", use_container_width=True):
            st.session_state.mode_vue = "🧠 Traducteur"
            st.rerun()
        if p4.button("📚 Carnet", use_container_width=True):
            st.session_state.mode_vue = "📚 Bibliothèque"
            st.rerun()

    for idx, m in enumerate(st.session_state.chat_ia):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m["role"] == "assistant":
                c_aud, c_sav = st.columns([1.3, 1.5])
                if c_aud.button("🔊 Écouter", key=f"aud_ia_{idx}"):
                    ph = extraire_phrases(m["content"])
                    a = generer_audio(ph[0] if ph else m["content"][:180], pays)
                    if a:
                        st.audio(a, format="audio/mp3")
                if not st.session_state.temp_chat and c_sav.button("📌 Sauver", key=f"sav_ia_{idx}"):
                    sauver_carnet(f"💬 Chat IA ({pays})", m["content"])
                    st.toast("Enregistré dans la Bibliothèque !")
                    st.rerun()

    mic_ia = st.audio_input("🔵 Parler à WorkAbroad AI (Vocal) :")
    prompt_ia = st.chat_input("Demander à WorkAbroad AI...")

    entree_txt, entree_api = None, None
    if mic_ia is not None and mic_ia.getvalue() != st.session_state.get("last_mic_ia"):
        st.session_state.last_mic_ia = mic_ia.getvalue()
        entree_txt = "🎙️ *(Message vocal)*"
        entree_api = [types.Part.from_bytes(data=mic_ia.getvalue(), mime_type="audio/wav")]
    elif prompt_ia:
        entree_txt = prompt_ia
        entree_api = [prompt_ia]

    if entree_txt and entree_api:
        st.session_state.chat_ia.append({"role": "user", "content": entree_txt})
        hist = "\n".join([f"{x['role']}: {x['content']}" for x in st.session_state.chat_ia[-6:]])
        sys_prompt = f"Tu es WorkAbroad AI, assistant expert en anglais professionnel et culture d'entreprise ({pays}, poste : {poste}, canal : {canal}). Réponds en français de manière claire et directe avec des exemples anglais naturels entre guillemets doubles \"...\"."
        with st.spinner("WorkAbroad AI réfléchit..."):
            rep, err = demander_gemini([f"Historique :\n{hist}\nDemande :"] + entree_api, sys_prompt)
            if rep:
                st.session_state.chat_ia.append({"role": "assistant", "content": rep})
                st.rerun()
            else:
                st.session_state.chat_ia.pop()
                st.error(f"Erreur API Gemini : {err}")
elif vue == "🎯 Kit Terrain":
    st.subheader("🎯 Kit Mots-Clés Terrain")
    b1, b2, b3 = st.columns(3)
    if b1.button("📊 Point manager", use_container_width=True):
        st.session_state.sit = "Faire un point hebdomadaire avec mon manager et signaler un léger retard."
    if b2.button("🤝 Réunion client", use_container_width=True):
        st.session_state.sit = "Me présenter lors d'un premier appel client et cerner leurs besoins."
    if b3.button("💰 Négocier délai", use_container_width=True):
        st.session_state.sit = "Expliquer poliment que la deadline est trop courte et proposer un nouveau planning."
    sit = st.text_area("Décris ta situation :", value=st.session_state.get("sit", ""), height=85)
    if st.button("Générer mon kit terrain", type="primary", use_container_width=True) and poste and sit:
        with st.spinner("Analyse des codes locaux..."):
            res, err = demander_gemini(f"Coach anglais pro. Pays:{pays}, Poste:{poste}, Canal:{canal}, Situation:{sit}. Donne: 1. 5 expressions idiomatiques terrain avec traduction, usage et exemple anglais entre guillemets doubles \"...\". 2. L'erreur culturelle n°1 à éviter.")
            if res:
                st.session_state.kit = res
                sauver_carnet(f"🎯 Kit ({pays} - {sit[:35]}...)", res)
                st.rerun()
            else:
                st.error(f"Erreur API : {err}")
    if "kit" in st.session_state:
        st.markdown(st.session_state.kit)
        for p in extraire_phrases(st.session_state.kit):
            st.caption(f"🗣️ *« {p} »*")
            aud = generer_audio(p, pays)
            if aud:
                st.audio(aud, format="audio/mp3")

elif vue == "🎙️ Simulateur Vocal":
    st.subheader("🎙️ Simulateur de Réunion & Entretien")
    inter = st.selectbox("Interlocuteur :", ["Un manager direct et pressé", "Un recruteur en entretien", "Un client exigeant", "Un collègue en réunion d'équipe"])
    s1, s2, s3 = st.columns(3)
    start = s1.button("🎬 Démarrer", use_container_width=True)
    bilan = s2.button("🏁 Bilan", use_container_width=True)
    if s3.button("🔄 Reset", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pop("bilan_txt", None)
        st.session_state.pop("last_aud", None)
        st.rerun()
    if start:
        with st.spinner("Démarrage..."):
            ouv, err = demander_gemini(f"Joue {inter} ({poste}, {pays}, {canal}). Lance la discussion en anglais (2-3 phrases naturelles) avec une question concrète. 100% anglais.")
            if ouv:
                st.session_state.messages = [{"role": "assistant", "content": ouv}]
                st.session_state.pop("bilan_txt", None)
                st.rerun()
            else:
                st.error(f"Erreur API : {err}")
    with st.container(height=340):
        if not st.session_state.messages:
            st.info("Clique sur **🎬 Démarrer** ou écris/parle ci-dessous.")
        for m in st.session_state.messages:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])
    if st.session_state.messages and st.session_state.messages[-1]["role"] == "assistant":
        if st.button(f"🔊 Écouter la réplique ({pays})"):
            aud = generer_audio(st.session_state.messages[-1]["content"].split("---")[0], pays)
            if aud:
                st.audio(aud, format="audio/mp3")
    if bilan and len(st.session_state.messages) >= 2:
        with st.spinner("Rédaction du bilan..."):
            hist = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.messages])
            rb, err = demander_gemini(f"Analyse cette simulation ({pays}, {poste}, {inter}):\n{hist}\nDonne en français: 1. Note /20. 2. 2 points forts. 3. 2 réflexes à corriger. 4. 3 expressions natives.")
            if rb:
                st.session_state.bilan_txt = rb
                sauver_carnet(f"🏁 Bilan ({inter} - {pays})", rb)
                st.rerun()
    if "bilan_txt" in st.session_state:
        with st.container(border=True):
            st.markdown(st.session_state.bilan_txt)
    mic = st.audio_input("🔵 Répondre à l'oral :")
    txt = st.chat_input("Ou écris ta réponse en anglais...")
    msg_u, api_u = None, None
    if mic is not None and mic.getvalue() != st.session_state.get("last_aud"):
        st.session_state.last_aud = mic.getvalue()
        msg_u, api_u = "🎙️ *(Message vocal)*", [types.Part.from_bytes(data=mic.getvalue(), mime_type="audio/wav")]
    elif txt:
        msg_u, api_u = txt, [txt]
    if msg_u and api_u:
        st.session_state.messages.append({"role": "user", "content": msg_u})
        hist = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.messages])
        sys_c = f"Joue {inter} ({poste}, {pays}, {canal}). Réponds en anglais naturel. Puis ajoute '---' et en français: **💡 Feedback Coach :** ce que tu as compris + reformulation native + note /10."
        with st.spinner("Réponse en cours..."):
            rep, err = demander_gemini([f"Historique:\n{hist}\nRéponse:"] + api_u, sys_c)
            if rep:
                st.session_state.messages.append({"role": "assistant", "content": rep})
                if "---" in rep:
                    sauver_carnet(f"💡 Coach ({pays})", rep.split("---", 1)[1].strip())
                st.rerun()
            else:
                st.session_state.messages.pop()
                st.error(f"Erreur API : {err}")

elif vue == "🧠 Traducteur":
    st.subheader("🧠 Traducteur d'Intention")
    intent = st.text_area("Écris en français ce que tu veux faire passer :", height=85)
    if st.button("Traduire en anglais natif", type="primary", use_container_width=True) and intent:
        with st.spinner("Calibration culturelle..."):
            rt, err = demander_gemini(f"Communication pro ({pays}, {poste}, {canal}). Idée: \"{intent}\". Donne 3 versions anglaises entre guillemets doubles \"...\" : 1. Diplomate 2. Directe 3. Ultra-Native + sous-texte culturel en français.")
            if rt:
                st.session_state.trad = rt
                sauver_carnet(f"🧠 Traduction ({intent[:35]}...)", rt)
                st.rerun()
            else:
                st.error(f"Erreur API : {err}")
    if "trad" in st.session_state:
        st.markdown(st.session_state.trad)
        for i, p in enumerate(extraire_phrases(st.session_state.trad)):
            st.caption(f"**Option {i+1} :** *« {p} »*")
            aud = generer_audio(p, pays)
            if aud:
                st.audio(aud, format="audio/mp3")

elif vue == "📚 Bibliothèque":
    st.subheader("📚 Bibliothèque & Carnet de Terrain")
    if not notes:
        st.info("Ta bibliothèque est vide. Pose une question dans le Chat IA ou lance un outil !")
    else:
        export = "# WorkAbroad AI - Fiche Mémo\n\n" + "\n\n---\n\n".join([f"### {e['categorie']}\n{e['contenu']}" for e in notes])
        d1, d2 = st.columns([2, 1])
        d1.download_button("⬇️ Télécharger (.txt)", export.encode("utf-8"), "workabroad_memo.txt", "text/plain", type="primary", use_container_width=True)
        if d2.button("🗑️ Vider", use_container_width=True):
            if st.session_state.user:
                supabase.table("carnet").delete().eq("user_id", st.session_state.user.id).execute()
            else:
                st.session_state.carnet_local = []
            st.rerun()
        with st.expander("📋 Copier toute la fiche en 1 clic"):
            st.code(export, language="markdown")
        for e in notes:
            with st.container(border=True):
                st.markdown(f"### {e['categorie']}")
                st.markdown(e["contenu"])
