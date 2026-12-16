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
    "messages": [], "mode_vue": "💬 Chat", "temp_chat": False,
    "pays": "États-Unis 🇺🇸", "poste": "Ingénieur / Tech", "canal": "Oral / Réunion",
    "recherche_active": None, "projets": [{"nom": "Mission & Expat", "note": "Notes clés, deadlines et codes locaux"}],
    "projet_actif": "Mission & Expat", "notif_toast": True, "auto_save_chat": False, "vitesse_note": "Standard",
    "plan_beta": "Starter", "req_utilisees": 0, "limite_starter": 5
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
    button[kind="secondary"] {background-color: #FFFFFF !important; color: #1E293B !important; border: 1px solid #E2E8F0 !important; border-radius: 16px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 16px !important;}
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
    button[kind="secondary"] {background-color: #161B22 !important; color: #E2E8F0 !important; border: 1px solid #30363D !important; border-radius: 16px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 16px !important;}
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

def notifier(msg):
    if st.session_state.notif_toast:
        st.toast(msg)

def quota_disponible():
    if st.session_state.plan_beta != "Starter":
        return True
    return st.session_state.req_utilisees < st.session_state.limite_starter

def consommer_quota():
    if st.session_state.plan_beta == "Starter":
        st.session_state.req_utilisees += 1

def nettoyer_texte_audio(texte):
    propre = re.sub(r"[#*_`>]+", " ", texte)
    propre = re.sub(r"\s+", " ", propre).strip()
    return propre[:1800]

def demander_gemini(contenu, sys_inst=None):
    if not quota_disponible():
        return None, "QUOTA_ATTEINT"
    cfg = types.GenerateContentConfig(system_instruction=sys_inst) if sys_inst else None
    derniere_err = ""
    for modele in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"]:
        try:
            rep = client.models.generate_content(model=modele, contents=contenu, config=cfg)
            if rep and rep.text:
                consommer_quota()
                return rep.text, None
        except Exception as e:
            derniere_err = str(e)
    return None, derniere_err

def generer_audio(texte, pays, complet=False):
    try:
        cible = nettoyer_texte_audio(texte) if complet else texte
        langue = "fr" if (complet and re.search(r"\b(bonjour|voici|pour|avec|dans|vous|une|des)\b", cible.lower())) else "en"
        tts = gTTS(text=cible, lang=langue, tld=ACCENTS.get(pays, "com") if langue == "en" else "fr")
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
    tag = f"[{st.session_state.projet_actif}] {cat}"
    if st.session_state.user:
        try:
            supabase.table("carnet").insert({"user_id": st.session_state.user.id, "categorie": tag, "contenu": txt}).execute()
            return
        except Exception:
            pass
    st.session_state.carnet_local.insert(0, {"categorie": tag, "contenu": txt})

def lire_carnet():
    if st.session_state.user:
        try:
            return supabase.table("carnet").select("*").eq("user_id", st.session_state.user.id).order("id", desc=True).execute().data or []
        except Exception:
            pass
    return st.session_state.carnet_local

def supprimer_note(note):
    if st.session_state.user and "id" in note:
        try:
            supabase.table("carnet").delete().eq("id", note["id"]).execute()
            return
        except Exception:
            pass
    st.session_state.carnet_local = [x for x in st.session_state.carnet_local if x != note]
notes = lire_carnet()

with st.sidebar:
    if st.button("✏️ Nouveau chat", type="primary", key="side_new_chat", use_container_width=True):
        st.session_state.chat_ia = []
        st.session_state.recherche_active = None
        st.session_state.mode_vue = "💬 Chat"
        st.rerun()

    filtre_rech = st.text_input("🔍 Rechercher", placeholder="Filtrer mes recherches...", key="side_search_filter", label_visibility="collapsed")

    st.markdown("**🕒 Recherches récentes**")
    recherches_aff = [n for n in notes if not filtre_rech or filtre_rech.lower() in n["categorie"].lower() or filtre_rech.lower() in n["contenu"].lower()]
    if not recherches_aff:
        st.caption("Aucune recherche sauvegardée.")
    else:
        for idx_r, r_item in enumerate(recherches_aff[:6]):
            titre_r = r_item["categorie"].split("] ", 1)[-1][:30]
            if st.button(f"🔎 {titre_r}", key=f"side_rec_{idx_r}", use_container_width=True):
                st.session_state.recherche_active = r_item
                st.session_state.mode_vue = "🔍 Recherche"
                st.rerun()

    st.divider()
    st.markdown("**🧭 Espaces**")
    espaces = [
        ("💬 Chat", "side_nav_chat"),
        ("📁 Projets", "side_nav_projets"),
        ("🧩 Plugins", "side_nav_plugins"),
        ("📡 Remote", "side_nav_remote"),
        (f"📚 Bibliothèque ({len(notes)})", "side_nav_bib"),
        ("💎 Bêta & Plans", "side_nav_beta"),
    ]
    for label_e, key_e in espaces:
        if st.button(label_e, key=key_e, use_container_width=True):
            st.session_state.recherche_active = None
            st.session_state.mode_vue = label_e.split(" (")[0]
            st.rerun()

    if st.button("⚙️ Settings", key="side_nav_settings", use_container_width=True):
        st.session_state.recherche_active = None
        st.session_state.mode_vue = "⚙️ Settings"
        st.rerun()

    st.divider()
    if st.session_state.plan_beta == "Starter":
        restant = max(0, st.session_state.limite_starter - st.session_state.req_utilisees)
        st.caption(f"Plan **Starter** • **{restant}/{st.session_state.limite_starter}** requêtes")
        if st.button("🚀 Activer Pro Bêta (0 €)", key="side_quick_pro", use_container_width=True):
            st.session_state.plan_beta = "Expat Pro (Bêta)"
            notifier("Pass Expat Pro Bêta activé !")
            st.rerun()
    else:
        st.caption(f"Plan actif : **{st.session_state.plan_beta}** ♾️")

pays, poste, canal = st.session_state.pays, st.session_state.poste, st.session_state.canal

top_l, top_temp, top_acc = st.columns([4.4, 1.8, 0.8])
with top_l:
    st.caption(f"🌍 **{pays}** • {poste} • `BÊTA`")
with top_temp:
    st.session_state.temp_chat = st.toggle("⏳ Temporaire", value=st.session_state.temp_chat, key="top_temp_toggle", help="Aucun enregistrement dans les recherches")
with top_acc:
    with st.popover("⋮", use_container_width=True):
        if st.button("💎 Bêta & Plans", key="pop_beta_plans", use_container_width=True):
            st.session_state.mode_vue = "💎 Bêta & Plans"
            st.rerun()
        if st.button("⚙️ Settings", key="pop_settings", use_container_width=True):
            st.session_state.mode_vue = "⚙️ Settings"
            st.rerun()
        st.divider()
        if st.session_state.user:
            st.caption(f"**{st.session_state.user.email}**")
            if st.button("🚪 Déconnexion", key="pop_logout", use_container_width=True):
                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass
                st.session_state.user = None
                st.rerun()
        else:
            st.caption("Connexion pour carnet cloud")
            if st.button("🔑 Se connecter / Compte", type="primary", key="pop_login_nav", use_container_width=True):
                st.session_state.mode_vue = "⚙️ Settings"
                st.rerun()

vue = st.session_state.mode_vue

if vue == "🔍 Recherche" and st.session_state.recherche_active:
    rec = st.session_state.recherche_active
    st.subheader(f"🔎 {rec['categorie']}")
    with st.container(border=True):
        st.markdown(rec["contenu"])
    c_act1, c_act2, c_act3 = st.columns(3)
    if c_act1.button("💬 Continuer dans le chat", type="primary", key="rec_resume_chat", use_container_width=True):
        st.session_state.chat_ia = [
            {"role": "user", "content": f"Reprise de la recherche : {rec['categorie']}"},
            {"role": "assistant", "content": rec["contenu"]},
        ]
        st.session_state.mode_vue = "💬 Chat"
        st.rerun()
    if c_act2.button("🔊 Écouter tout", key="rec_listen_all", use_container_width=True):
        aud = generer_audio(rec["contenu"], pays, complet=True)
        if aud:
            st.audio(aud, format="audio/mp3")
    if c_act3.button("🗑️ Supprimer", key="rec_delete", use_container_width=True):
        supprimer_note(rec)
        st.session_state.recherche_active = None
        st.session_state.mode_vue = "💬 Chat"
        notifier("Recherche supprimée")
        st.rerun()

elif vue == "💬 Chat":
    if not st.session_state.chat_ia:
        st.markdown("<div style='height:4vh'></div>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center; font-size:3rem; font-weight:800; letter-spacing:-0.03em; margin-bottom:0.2rem;'>🌍 WorkAbroad AI <span style='font-size:0.9rem; vertical-align:middle; padding:3px 8px; border-radius:8px; background:#2563EB; color:#FFFFFF;'>BÊTA</span></h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; opacity:0.7; font-size:1.05rem; margin-bottom:1.5rem;'>Pose ta question, colle un mail ou lance un espace</p>", unsafe_allow_html=True)

        p1, p2, p3, p4 = st.columns(4)
        if p1.button("📁 Projets", key="home_nav_projets", use_container_width=True):
            st.session_state.mode_vue = "📁 Projets"
            st.rerun()
        if p2.button("🧩 Plugins", key="home_nav_plugins", use_container_width=True):
            st.session_state.mode_vue = "🧩 Plugins"
            st.rerun()
        if p3.button("📡 Remote", key="home_nav_remote", use_container_width=True):
            st.session_state.mode_vue = "📡 Remote"
            st.rerun()
        if p4.button("💎 Bêta & Plans", key="home_nav_beta", use_container_width=True):
            st.session_state.mode_vue = "💎 Bêta & Plans"
            st.rerun()

    for idx, m in enumerate(st.session_state.chat_ia):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m["role"] == "assistant":
                c_aud, c_sav = st.columns([1.4, 1.7])
                if c_aud.button("🔊 Écouter tout", key=f"chat_aud_{idx}"):
                    a = generer_audio(m["content"], pays, complet=True)
                    if a:
                        st.audio(a, format="audio/mp3")
                if not st.session_state.temp_chat and c_sav.button("📌 Sauver recherche", key=f"chat_sav_{idx}"):
                    titre_q = st.session_state.chat_ia[idx - 1]["content"][:32] if idx > 0 else "Réponse IA"
                    sauver_carnet(f"💬 {titre_q}", m["content"])
                    notifier("Ajouté aux Recherches récentes !")
                    st.rerun()

    mic_ia = st.audio_input("🔵 Parler à WorkAbroad AI (Vocal) :", key="chat_mic_input")
    prompt_ia = st.chat_input("Demander à WorkAbroad AI...", key="chat_text_input")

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
                if st.session_state.auto_save_chat and not st.session_state.temp_chat:
                    sauver_carnet(f"💬 {entree_txt[:32]}", rep)
                st.rerun()
            else:
                st.session_state.chat_ia.pop()
                if err == "QUOTA_ATTEINT":
                    st.warning("Limite gratuite Starter atteinte (5 requêtes). Active le pass **Expat Pro Bêta** gratuitement dans **💎 Bêta & Plans** !")
                else:
                    st.error(f"Erreur API Gemini : {err}")
elif vue == "📁 Projets":
    st.subheader("📁 Projets & Dossiers")
    noms_proj = [p["nom"] for p in st.session_state.projets]
    sel_p = st.selectbox("Dossier actif :", noms_proj, index=noms_proj.index(st.session_state.projet_actif) if st.session_state.projet_actif in noms_proj else 0, key="proj_select")
    st.session_state.projet_actif = sel_p
    for p in st.session_state.projets:
        if p["nom"] == sel_p:
            with st.container(border=True):
                st.markdown(f"**{p['nom']}**")
                p["note"] = st.text_area("Contexte / objectifs du projet :", value=p["note"], height=90, key=f"proj_note_{sel_p}")
    with st.form("nouveau_projet", clear_on_submit=True):
        np_nom = st.text_input("Nouveau projet (ex: Entretien Londres, Sprint Produit...)")
        if st.form_submit_button("➕ Créer le projet", type="primary") and np_nom.strip():
            st.session_state.projets.append({"nom": np_nom.strip(), "note": ""})
            st.session_state.projet_actif = np_nom.strip()
            notifier(f"Projet '{np_nom.strip()}' créé")
            st.rerun()

elif vue == "🧩 Plugins":
    st.subheader("🧩 Plugins & Modules")
    ong_p1, ong_p2, ong_p3 = st.tabs(["🎯 Kit Terrain", "🧠 Traducteur", "🎙️ Simulateur"])
    with ong_p1:
        sit = st.text_area("Situation terrain :", placeholder="Ex: Point hebdo avec retard, négociation délai...", height=80, key="plug_kit_sit")
        if st.button("Générer Kit Terrain", type="primary", key="plug_kit_btn", use_container_width=True) and sit:
            with st.spinner("Analyse..."):
                res, err = demander_gemini(f"Coach anglais pro. Pays:{pays}, Poste:{poste}, Canal:{canal}, Situation:{sit}. Donne 5 expressions idiomatiques avec traduction, usage et exemple anglais entre guillemets doubles \"...\", plus l'erreur culturelle n°1.")
                if res:
                    st.session_state.kit_out = res
                    sauver_carnet(f"🎯 {sit[:30]}", res)
                    notifier("Sauvegardé dans les Recherches récentes")
                    st.rerun()
                elif err == "QUOTA_ATTEINT":
                    st.warning("Quota Starter atteint. Passe en **Expat Pro Bêta** dans **💎 Bêta & Plans**.")
        if "kit_out" in st.session_state:
            st.markdown(st.session_state.kit_out)
    with ong_p2:
        intent = st.text_area("Idée à formuler en français :", height=80, key="plug_trad_intent")
        if st.button("Traduire (3 nuances)", type="primary", key="plug_trad_btn", use_container_width=True) and intent:
            with st.spinner("Calibration..."):
                rt, err = demander_gemini(f"Communication pro ({pays}, {poste}, {canal}). Idée: \"{intent}\". Donne 3 versions anglaises entre guillemets doubles \"...\" : 1. Diplomate 2. Directe 3. Ultra-Native + sous-texte culturel.")
                if rt:
                    st.session_state.trad_out = rt
                    sauver_carnet(f"🧠 {intent[:30]}", rt)
                    notifier("Sauvegardé dans les Recherches récentes")
                    st.rerun()
                elif err == "QUOTA_ATTEINT":
                    st.warning("Quota Starter atteint. Passe en **Expat Pro Bêta** dans **💎 Bêta & Plans**.")
        if "trad_out" in st.session_state:
            st.markdown(st.session_state.trad_out)
    with ong_p3:
        inter = st.selectbox("Interlocuteur :", ["Manager pressé", "Recruteur", "Client exigeant", "Collègue"], key="plug_sim_inter")
        if st.button("🎬 Lancer la simulation", type="primary", key="plug_sim_start", use_container_width=True):
            ouv, _ = demander_gemini(f"Joue {inter} ({poste}, {pays}, {canal}). Lance en anglais (2 phrases) avec une question concrète.")
            if ouv:
                st.session_state.messages = [{"role": "assistant", "content": ouv}]
                st.rerun()
        for m in st.session_state.messages:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])
        rep_sim = st.chat_input("Ta réponse en anglais dans le simulateur...", key="plug_sim_input")
        if rep_sim and st.session_state.messages:
            st.session_state.messages.append({"role": "user", "content": rep_sim})
            r_s, _ = demander_gemini(f"Joue {inter} ({pays}, {poste}). Historique: {st.session_state.messages[-4:]}. Réponds en anglais puis ajoute '---' et **💡 Feedback :** en français.")
            if r_s:
                st.session_state.messages.append({"role": "assistant", "content": r_s})
                st.rerun()

elif vue == "📡 Remote":
    st.subheader("📡 Mode Remote (Réponse Express Terrain)")
    st.caption("Pour répondre vite en réunion, en déplacement ou sur Slack/Teams.")
    msg_recu = st.text_area("Message reçu ou situation rapide :", placeholder="Ex: On me demande 'Can we circle back on this EOD?'", height=85, key="remote_input")
    if st.button("⚡ Réponse express", type="primary", key="remote_btn", use_container_width=True) and msg_recu:
        with st.spinner("Réponse rapide..."):
            rr, err = demander_gemini(f"Mode Remote express ({pays}, {poste}, {canal}). Entrée : \"{msg_recu}\". Donne : 1. Ce que ça veut dire en 1 ligne. 2. Une réponse prête à envoyer entre guillemets doubles \"...\". 3. Action immédiate.")
            if rr:
                st.session_state.remote_out = rr
                sauver_carnet(f"📡 {msg_recu[:30]}", rr)
                notifier("Sauvegardé dans les Recherches récentes")
                st.rerun()
            elif err == "QUOTA_ATTEINT":
                st.warning("Quota Starter atteint. Passe en **Expat Pro Bêta** dans **💎 Bêta & Plans**.")
    if "remote_out" in st.session_state:
        with st.container(border=True):
            st.markdown(st.session_state.remote_out)

elif vue == "📚 Bibliothèque":
    st.subheader("📚 Bibliothèque")
    if not notes:
        st.info("Aucune recherche enregistrée pour le moment.")
    else:
        export = "# WorkAbroad AI - Bibliothèque\n\n" + "\n\n---\n\n".join([f"### {e['categorie']}\n{e['contenu']}" for e in notes])
        st.download_button("⬇️ Exporter (.txt)", export.encode("utf-8"), "workabroad_bibliotheque.txt", "text/plain", type="primary", key="bib_export", use_container_width=True)
        for i_n, e in enumerate(notes):
            with st.container(border=True):
                st.markdown(f"### {e['categorie']}")
                st.markdown(e["contenu"])
                if st.button("🗑️ Supprimer", key=f"bib_del_{i_n}"):
                    supprimer_note(e)
                    st.rerun()

elif vue == "💎 Bêta & Plans":
    st.subheader("💎 WorkAbroad Bêta & Abonnements")
    st.caption(f"Plan actuel : **{st.session_state.plan_beta}** • En phase Bêta, les offres payantes sont testables gratuitement.")

    col_f, col_p, col_t = st.columns(3)
    with col_f:
        with st.container(border=True):
            st.markdown("### 🆓 Starter")
            st.markdown("**0 € / mois**")
            st.caption("• 5 requêtes IA / session\n• Chat & Recherches récentes\n• Carnet de session")
            if st.button("Choisir Starter", key="plan_starter", use_container_width=True):
                st.session_state.plan_beta = "Starter"
                notifier("Plan Starter activé")
                st.rerun()

    with col_p:
        with st.container(border=True):
            st.markdown("### 🚀 Expat Pro")
            st.markdown("**9,90 € / mois** *(0 € Bêta)*")
            st.caption("• Requêtes & Vocal illimités\n• Plugins complets & Remote\n• Carnet synchronisé")
            if st.button("Activer Pro Bêta", type="primary", key="plan_pro", use_container_width=True):
                st.session_state.plan_beta = "Expat Pro (Bêta)"
                notifier("Offre Expat Pro Bêta activée !")
                st.rerun()

    with col_t:
        with st.container(border=True):
            st.markdown("### 💼 Team")
            st.markdown("**29 € / mois** *(0 € Bêta)*")
            st.caption("• Tout Expat Pro\n• Dossiers Projets multi-missions\n• Exports & scénarios métiers")
            if st.button("Activer Team Bêta", key="plan_team", use_container_width=True):
                st.session_state.plan_beta = "Team (Bêta)"
                notifier("Offre Team Bêta activée !")
                st.rerun()

elif vue == "⚙️ Settings":
    st.subheader("⚙️ Settings")
    s_acc, s_gen, s_not, s_voi = st.tabs(["Account", "General", "Notifications", "Voice"])

    with s_acc:
        st.info(f"Abonnement actif : **{st.session_state.plan_beta}**")
        if st.session_state.user:
            st.success(f"Connecté : **{st.session_state.user.email}**")
            if st.button("🚪 Se déconnecter", key="set_logout", use_container_width=True):
                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass
                st.session_state.user = None
                st.rerun()
        else:
            t_in, t_up = st.tabs(["Connexion", "Inscription"])
            with t_in:
                with st.form("s_login"):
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
                with st.form("s_signup"):
                    em2 = st.text_input("Email")
                    pw2 = st.text_input("Mot de passe (6 car.)", type="password")
                    if st.form_submit_button("Créer le compte", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_up({"email": em2.strip(), "password": pw2})
                            if r.user:
                                st.session_state.user = r.user
                                sync_carnet(r.user.id)
                                st.rerun()
                        except Exception as e:
                            st.error(f"Erreur : {e}")

    with s_gen:
        clair = st.toggle("☀️ Mode Clair (désactivé = Mode Sombre)", value=(st.session_state.theme == "light"), key="set_theme_toggle")
        if ("light" if clair else "dark") != st.session_state.theme:
            st.session_state.theme = "light" if clair else "dark"
            st.rerun()
        st.session_state.pays = st.selectbox("Pays cible", list(ACCENTS.keys()), index=list(ACCENTS.keys()).index(st.session_state.pays), key="set_pays")
        st.session_state.poste = st.text_input("Poste / secteur", value=st.session_state.poste, key="set_poste")
        st.session_state.canal = st.selectbox("Canal", ["Oral / Réunion", "Slack / Teams", "Email professionnel"], index=["Oral / Réunion", "Slack / Teams", "Email professionnel"].index(st.session_state.canal), key="set_canal")
        st.session_state.auto_save_chat = st.toggle("Sauvegarder automatiquement chaque réponse du chat", value=st.session_state.auto_save_chat, key="set_autosave")

    with s_not:
        st.session_state.notif_toast = st.toggle("Afficher les confirmations rapides (toast)", value=st.session_state.notif_toast, key="set_notif_toggle")
        st.caption("Les alertes d'erreur API restent toujours visibles en cas de souci.")

    with s_voi:
        st.session_state.pays = st.selectbox("Accent vocal anglais", list(ACCENTS.keys()), index=list(ACCENTS.keys()).index(st.session_state.pays), key="voice_pays")
        st.session_state.vitesse_note = st.select_slider("Style de restitution vocal", options=["Concise", "Standard", "Détaillé"], value=st.session_state.vitesse_note, key="voice_style")
        test_txt = st.text_input("Tester la voix :", value="Let's sync on the action items before EOD.", key="voice_test_txt")
        if st.button("🔊 Lire l'extrait", type="primary", key="voice_test_btn"):
            aud = generer_audio(test_txt, st.session_state.pays, complet=False)
            if aud:
                st.audio(aud, format="audio/mp3")
