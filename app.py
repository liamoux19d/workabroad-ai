import io
import re
import time
import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS
from supabase import create_client, Client

st.set_page_config(page_title="WorkAbroad AI", page_icon="🌍", layout="centered")

for k, v in [("theme", "dark"), ("user", None), ("carnet_local", []), ("messages", []), ("chat_ia", [])]:
    if k not in st.session_state:
        st.session_state[k] = v

if st.session_state.theme == "light":
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background-color: #F8FAFC !important; color: #0F172A !important;}
    .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp li {color: #0F172A !important;}
    [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stChatMessage"], [data-testid="stPopoverBody"] {background-color: #FFFFFF !important; border-color: #E2E8F0 !important; border-radius: 12px !important;}
    input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"] > div {background-color: #FFFFFF !important; color: #0F172A !important; border-color: #CBD5E1 !important; border-radius: 10px !important;}
    button[kind="secondary"] {background-color: #FFFFFF !important; color: #1E293B !important; border: 1px solid #CBD5E1 !important; border-radius: 10px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 10px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
    </style>""", unsafe_allow_html=True)
else:
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background-color: #0B0F19 !important; color: #F1F5F9 !important;}
    [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stChatMessage"], [data-testid="stPopoverBody"] {background-color: #111827 !important; border-color: #1F2937 !important; border-radius: 12px !important;}
    input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"] > div {background-color: #111827 !important; color: #F1F5F9 !important; border-color: #374151 !important; border-radius: 10px !important;}
    button[kind="secondary"] {background-color: #111827 !important; color: #E2E8F0 !important; border: 1px solid #374151 !important; border-radius: 10px !important;}
    button[kind="primary"] {background-color: #3B82F6 !important; border: none !important; border-radius: 10px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
    </style>""", unsafe_allow_html=True)

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

@st.cache_resource
def init_supabase() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

supabase = init_supabase()
ACCENTS = {"États-Unis 🇺🇸": "com", "Royaume-Uni 🇬🇧": "co.uk", "Australie 🇦🇺": "com.au", "Canada 🇨🇦": "ca", "Irlande 🇮🇪": "ie"}

def demander_gemini(contenu, sys_inst=None):
    cfg = types.GenerateContentConfig(system_instruction=sys_inst) if sys_inst else None
    for i in range(2):
        try:
            return client.models.generate_content(model="gemini-3.5-flash-lite", contents=contenu, config=cfg).text
        except Exception:
            if i == 0:
                time.sleep(1.5)
    return None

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
col_sp, col_m = st.columns([6.2, 0.8])
with col_m:
    with st.popover("⋮", use_container_width=True):
        st.markdown("**🎨 Apparence**")
        clair = st.toggle("☀️ Mode Clair" if st.session_state.theme == "light" else "🌙 Mode Sombre", value=(st.session_state.theme == "light"))
        if ("light" if clair else "dark") != st.session_state.theme:
            st.session_state.theme = "light" if clair else "dark"
            st.rerun()
        st.divider()
        st.markdown("**👤 Mon Compte**")
        if st.session_state.user:
            st.caption(f"Connecté : **{st.session_state.user.email}**")
            if st.button("🚪 Se déconnecter", use_container_width=True):
                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass
                st.session_state.user = None
                st.rerun()
        else:
            st.caption("Connecte-toi pour sauvegarder ton carnet.")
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
                    pw2 = st.text_input("Mot de passe (6 car. min)", type="password")
                    if st.form_submit_button("Créer mon compte", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_up({"email": em2.strip(), "password": pw2})
                            if r.user:
                                st.session_state.user = r.user
                                sync_carnet(r.user.id)
                                st.rerun()
                        except Exception as e:
                            st.error(f"Erreur : {e}")

st.markdown("<h1 style='text-align:center; font-size:2.8rem; font-weight:800; letter-spacing:-0.03em; margin-top:-0.5rem; margin-bottom:0.2rem;'>🌍 WorkAbroad AI</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center; opacity:0.75; font-size:1.05rem; margin-bottom:1.2rem;'>Ton assistant IA d'anglais professionnel & codes culturels</p>", unsafe_allow_html=True)

with st.expander("⚙️ Configurer mon pays, poste & canal", expanded=False):
    c1, c2, c3 = st.columns(3)
    pays = c1.selectbox("Pays cible", list(ACCENTS.keys()))
    poste = c2.text_input("Ton poste / secteur", value="Ingénieur / Tech")
    canal = c3.selectbox("Canal", ["Oral / Réunion", "Slack / Teams", "Email professionnel"])

statut = f"Connecté (**{st.session_state.user.email}**)" if st.session_state.user else "Essai libre • *Menu `⋮` pour sauvegarder*"
st.markdown(f"<p style='text-align:center; font-size:0.85rem; opacity:0.7;'>{statut} • <b>{pays}</b> • <b>{poste}</b> ({canal})</p>", unsafe_allow_html=True)

notes = lire_carnet()
tab_ia, tab1, tab2, tab3, tab4 = st.tabs(["🤖 Assistant IA", "🎯 Kit Terrain", "💬 Simulateur", "🧠 Traducteur", f"📓 Carnet ({len(notes)})"])

# --- ONGLET 1 : ASSISTANT IA LIBRE (FAÇON RECHERCHE / CHATGPT) ---
with tab_ia:
    with st.form("search_ia", clear_on_submit=True):
        col_q, col_btn = st.columns([5, 1.3])
        q_ia = col_q.text_input("Recherche", placeholder="Pose une question, colle un mail à corriger, demande une expression...", label_visibility="collapsed")
        envoyer_ia = col_btn.form_submit_button("Envoyer", type="primary", use_container_width=True)

    q1, q2, q3, q4 = st.columns([1.4, 1.4, 1.4, 0.8])
    if q1.button("✉️ Corriger un mail", use_container_width=True):
        st.session_state.preset_ia = "Corrige ce mail professionnel en anglais naturel et propose une version plus fluide : "
    if q2.button("🔍 Décrypter un message", use_container_width=True):
        st.session_state.preset_ia = "Explique-moi le vrai sous-texte culturel de ce message reçu d'un collègue : "
    if q3.button("🗣️ Différence culturelle", use_container_width=True):
        st.session_state.preset_ia = f"Quelles sont les règles implicites à connaître au travail en {pays} ?"
    if q4.button("🗑️", help="Effacer la discussion", use_container_width=True):
        st.session_state.chat_ia = []
        st.rerun()

    if "preset_ia" in st.session_state:
        st.info(f"Copie et complète ce modèle dans la barre au-dessus :\n\n`{st.session_state.pop('preset_ia')}`")

    if envoyer_ia and q_ia:
        st.session_state.chat_ia.append({"role": "user", "content": q_ia})
        hist_ia = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.chat_ia[-6:]])
        sys_ia = f"Tu es WorkAbroad AI, un assistant expert en anglais professionnel et culture d'entreprise ({pays}, secteur : {poste}, canal : {canal}). Réponds en français de façon claire, directe, structurée et immédiatement actionnable, avec des exemples anglais naturels entre guillemets doubles \"...\"."
        with st.spinner("Recherche et rédaction..."):
            rep_ia = demander_gemini(f"Historique :\n{hist_ia}\nDemande : {q_ia}", sys_ia)
            if rep_ia:
                st.session_state.chat_ia.append({"role": "assistant", "content": rep_ia})
                st.rerun()
            else:
                st.session_state.chat_ia.pop()
                st.error("⏳ Serveur occupé, réessaie dans un instant.")

    if not st.session_state.chat_ia:
        st.caption("💡 Pose n'importe quelle question comme sur ChatGPT — ton profil pays & métier est déjà pris en compte automatiquement.")
    else:
        for idx, m in enumerate(st.session_state.chat_ia):
            with st.chat_message(m["role"]):
                st.markdown(m["content"])
                if m["role"] == "assistant":
                    if st.button("📌 Sauver dans le Carnet", key=f"save_ia_{idx}"):
                        sauver_carnet(f"🤖 Assistant IA ({pays})", m["content"])
                        st.toast("Ajouté au Carnet !")
                        st.rerun()
with tab1:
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
            res = demander_gemini(f"Coach anglais pro. Pays:{pays}, Poste:{poste}, Canal:{canal}, Situation:{sit}. Donne: 1. 5 expressions idiomatiques terrain avec traduction, usage et exemple anglais entre guillemets doubles \"...\". 2. L'erreur culturelle n°1 à éviter.")
            if res:
                st.session_state.kit = res
                sauver_carnet(f"🎯 Kit ({pays} - {sit[:35]}...)", res)
                st.rerun()
    if "kit" in st.session_state:
        st.markdown(st.session_state.kit)
        for p in extraire_phrases(st.session_state.kit):
            st.caption(f"🗣️ *« {p} »*")
            aud = generer_audio(p, pays)
            if aud:
                st.audio(aud, format="audio/mp3")

with tab2:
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
            ouv = demander_gemini(f"Joue {inter} ({poste}, {pays}, {canal}). Lance la discussion en anglais (2-3 phrases naturelles) avec une question concrète. 100% anglais.")
            if ouv:
                st.session_state.messages = [{"role": "assistant", "content": ouv}]
                st.session_state.pop("bilan_txt", None)
                st.rerun()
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
            rb = demander_gemini(f"Analyse cette simulation ({pays}, {poste}, {inter}):\n{hist}\nDonne en français: 1. Note /20. 2. 2 points forts. 3. 2 réflexes à corriger. 4. 3 expressions natives.")
            if rb:
                st.session_state.bilan_txt = rb
                sauver_carnet(f"🏁 Bilan ({inter} - {pays})", rb)
                st.rerun()
    if "bilan_txt" in st.session_state:
        with st.container(border=True):
            st.markdown(st.session_state.bilan_txt)
    mic = st.audio_input("🎙️ Répondre à l'oral :")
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
            rep = demander_gemini([f"Historique:\n{hist}\nRéponse:"] + api_u, sys_c)
            if rep:
                st.session_state.messages.append({"role": "assistant", "content": rep})
                if "---" in rep:
                    sauver_carnet(f"💡 Coach ({pays})", rep.split("---", 1)[1].strip())
                st.rerun()
            else:
                st.session_state.messages.pop()

with tab3:
    intent = st.text_area("Écris en français ce que tu veux faire passer :", height=85)
    if st.button("Traduire en anglais natif", type="primary", use_container_width=True) and intent:
        with st.spinner("Calibration culturelle..."):
            rt = demander_gemini(f"Communication pro ({pays}, {poste}, {canal}). Idée: \"{intent}\". Donne 3 versions anglaises entre guillemets doubles \"...\" : 1. Diplomate 2. Directe 3. Ultra-Native + sous-texte culturel en français.")
            if rt:
                st.session_state.trad = rt
                sauver_carnet(f"🧠 Traduction ({intent[:35]}...)", rt)
                st.rerun()
    if "trad" in st.session_state:
        st.markdown(st.session_state.trad)
        for i, p in enumerate(extraire_phrases(st.session_state.trad)):
            st.caption(f"**Option {i+1} :** *« {p} »*")
            aud = generer_audio(p, pays)
            if aud:
                st.audio(aud, format="audio/mp3")

with tab4:
    st.subheader("📓 Ton Carnet de Terrain")
    if not notes:
        st.info("Ton carnet est vide. Pose une question à l'Assistant IA, lance un Kit Terrain ou une traduction !")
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
    
