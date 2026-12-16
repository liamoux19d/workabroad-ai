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

# --- MASQUER LES BOUTONS GITHUB / MENU EN HAUT À DROITE ---
st.markdown(
    """
    <style>
    [data-testid="stToolbarActions"] {visibility: hidden;}
    footer {visibility: hidden;}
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

if "user" not in st.session_state:
    st.session_state.user = None


# ==========================================
# ÉCRAN DE CONNEXION / INSCRIPTION
# ==========================================
if st.session_state.user is None:
    st.title("🌍 WorkAbroad AI")
    st.caption("Ton coach d'anglais pro & codes culturels • Accès membre")

    tab_login, tab_signup = st.tabs(["🔑 Se connecter", "✨ Créer un compte"])

    with tab_login:
        with st.form("form_login"):
            email_login = st.text_input("Adresse email", placeholder="prenom@exemple.com")
            pwd_login = st.text_input("Mot de passe", type="password")
            submit_login = st.form_submit_button(
                "Accéder à mon espace", type="primary", use_container_width=True
            )

            if submit_login:
                if not email_login or not pwd_login:
                    st.warning("Remplis ton email et ton mot de passe.")
                else:
                    try:
                        res = supabase.auth.sign_in_with_password({
                            "email": email_login.strip(),
                            "password": pwd_login,
                        })
                        if res.user:
                            st.session_state.user = res.user
                            st.rerun()
                    except Exception:
                        st.error("Email ou mot de passe incorrect.")

    with tab_signup:
        with st.form("form_signup"):
            email_signup = st.text_input("Adresse email", placeholder="prenom@exemple.com")
            pwd_signup = st.text_input(
                "Choisis un mot de passe (6 caractères min.)", type="password"
            )
            submit_signup = st.form_submit_button(
                "Créer mon compte gratuit", type="primary", use_container_width=True
            )

            if submit_signup:
                if not email_signup or len(pwd_signup) < 6:
                    st.warning(
                        "Entre un email valide et un mot de passe d'au moins 6 caractères."
                    )
                else:
                    try:
                        res = supabase.auth.sign_up({
                            "email": email_signup.strip(),
                            "password": pwd_signup,
                        })
                        if res.user:
                            st.session_state.user = res.user
                            st.rerun()
                    except Exception as e:
                        st.error(f"Impossible de créer le compte : {e}")

    st.stop()


# ==========================================
# FONCTIONS PRINCIPALES (UTILISATEUR CONNECTÉ)
# ==========================================
user_id = st.session_state.user.id
user_email = st.session_state.user.email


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


def sauvegarder_dans_carnet(categorie, contenu):
    try:
        supabase.table("carnet").insert({
            "user_id": user_id,
            "categorie": categorie,
            "contenu": contenu,
        }).execute()
    except Exception:
        pass


def charger_carnet():
    try:
        res = (
            supabase.table("carnet")
            .select("*")
            .eq("user_id", user_id)
            .order("id", desc=True)
            .execute()
        )
        return res.data or []
    except Exception:
        return []


# --- EN-TÊTE & DÉCONNEXION ---
col_title, col_logout = st.columns([3.5, 1.2])
with col_title:
    st.title("🌍 WorkAbroad AI")
with col_logout:
    st.write("")
    if st.button("🚪 Déconnexion", use_container_width=True):
        try:
            supabase.auth.sign_out()
        except Exception:
            pass
        st.session_state.user = None
        st.session_state.messages = []
        st.rerun()

# --- RÉGLAGES ACCESSIBLES SUR TÉLÉPHONE & ORDI ---
with st.expander("⚙️ Configurer mon pays, poste & canal", expanded=True):
    col_p1, col_p2, col_p3 = st.columns(3)
    with col_p1:
        pays = st.selectbox("Pays cible", list(ACCENTS_PAYS.keys()))
    with col_p2:
        poste = st.text_input(
            "Ton poste / secteur",
            value="Ingénieur / Tech",
            placeholder="Ex: Finance, Marketing...",
        )
    with col_p3:
        canal = st.selectbox(
            "Canal",
            ["Oral / Réunion", "Slack / Teams", "Email professionnel"],
        )

st.caption(f"Connecté : **{user_email}** • **{pays}** • **{poste}** ({canal})")

entrees_carnet = charger_carnet()

tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 Kit Terrain",
    "💬 Simulateur",
    "🧠 Traducteur",
    f"📓 Carnet ({len(entrees_carnet)})",
])

# ==========================================
# ONGLET 1 : KIT MOTS-CLÉS TERRAIN
# ==========================================
with tab1:
    st.write("**Besoin d'inspiration pour tester ?** Clique sur un scénario :")
    c1, c2, c3 = st.columns(3)
    if c1.button("📊 Point avec mon manager", use_container_width=True):
        st.session_state.situation_input = (
            "Faire un point d'avancement hebdomadaire avec mon manager et signaler un léger retard."
        )
    if c2.button("🤝 Première réunion client", use_container_width=True):
        st.session_state.situation_input = (
            "Me présenter lors d'un premier appel client et poser des questions sur leurs besoins."
        )
    if c3.button("💰 Négocier un délai", use_container_width=True):
        st.session_state.situation_input = (
            "Expliquer poliment que la deadline est trop courte et proposer un nouveau planning."
        )

    situation = st.text_area(
        "Ou décris ta situation précise :",
        value=st.session_state.get("situation_input", ""),
        placeholder="Ex: Entretien technique, présentation devant l'équipe, apéro après le travail...",
        height=90,
    )

    if st.button("Générer mon kit terrain", type="primary", use_container_width=True):
        if not poste or not situation:
            st.warning("Renseigne ton poste en haut et décris ta situation.")
        else:
            with st.spinner("Analyse des codes locaux en cours..."):
                prompt_kit = f"""
                Tu es un coach expert en anglais professionnel pour expatriés.
                Pays : {pays} | Poste : {poste} | Canal : {canal} | Situation : {situation}
                Donne uniquement :
                1. 5 mots-clés ou expressions idiomatiques indispensables sur le terrain (adaptés au canal '{canal}').
                2. Pour chaque expression : traduction réelle, quand l'utiliser, et un exemple concret en anglais entre guillemets doubles "...".
                3. L'erreur culturelle n°1 à éviter absolument dans ce pays.
                """
                resultat = demander_gemini(prompt_kit)
                if resultat:
                    st.session_state.dernier_kit = resultat
                    sauvegarder_dans_carnet(
                        f"🎯 Kit Terrain ({pays} - {situation[:40]}...)", resultat
                    )
                    st.rerun()
                else:
                    st.error(
                        "⏳ Le serveur IA est momentanément surchargé. Réessaie dans quelques secondes !"
                    )

    if "dernier_kit" in st.session_state:
        st.markdown(st.session_state.dernier_kit)
        phrases_kit = extraire_phrases_anglaises(
            st.session_state.dernier_kit, max_phrases=3
        )
        if phrases_kit:
            st.divider()
            st.subheader(f"🔊 Écouter les phrases clés ({pays})")
            for phrase in phrases_kit:
                st.caption(f"🗣️ *« {phrase} »*")
                audio_fp = generer_audio(phrase, pays)
                if audio_fp:
                    st.audio(audio_fp, format="audio/mp3")

# ==========================================
# ONGLET 2 : SIMULATEUR CHAT & VOCAL
# ==========================================
with tab2:
    interlocuteur = st.selectbox(
        "Ton interlocuteur :",
        [
            "Un manager direct et pressé",
            "Un recruteur en entretien d'embauche",
            "Un client exigeant",
            "Un collègue lors d'un point d'équipe",
        ],
    )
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

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if lancer_scenario:
        with st.spinner("Ton interlocuteur démarre la réunion..."):
            prompt_ouverture = f"""
            Tu joues le rôle de : {interlocuteur} dans le secteur '{poste}' en {pays} (contexte : {canal}).
            Lance directement la conversation en anglais (2 à 3 phrases naturelles et réalistes du pays) en posant une première question concrète à l'utilisateur.
            N'ajoute pas de traduction française, reste 100% dans ton personnage.
            """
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
            st.info(
                f"Appuie sur **🎬 Démarrer** pour que **{interlocuteur.lower()}** lance l'échange, ou écris/parle directement ci-dessous."
            )
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if (
        st.session_state.messages
        and st.session_state.messages[-1]["role"] == "assistant"
    ):
        if st.button(f"🔊 Écouter la réplique ({pays})"):
            replique_anglaise = (
                st.session_state.messages[-1]["content"].split("---")[0].strip()
            )
            audio_chat = generer_audio(replique_anglaise, pays)
            if audio_chat:
                st.audio(audio_chat, format="audio/mp3")

    if demander_bilan:
        if len(st.session_state.messages) < 2:
            st.warning("Échange au moins 1 ou 2 messages avant de générer ton bilan !")
        else:
            with st.spinner("Rédaction de ton bilan personnalisé..."):
                historique_bilan = "\n".join(
                    [
                        f"{m['role'].upper()}: {m['content']}"
                        for m in st.session_state.messages
                    ]
                )
                prompt_bilan = f"""
                Analyse cette simulation professionnelle en anglais ({pays}, secteur : {poste}, interlocuteur : {interlocuteur}).
                Conversation :
                {historique_bilan}

                Fais un bilan structuré en français :
                1. **Note globale sur 20** (crédibilité professionnelle + naturel linguistique).
                2. **Tes 2 points forts** dans cet échange.
                3. **Les 2 réflexes à corriger** (tournures trop scolaires ou décalage culturel).
                4. **3 expressions natives** que tu aurais pu placer pour briller.
                """
                res_bilan = demander_gemini(prompt_bilan)
                if res_bilan:
                    st.session_state.bilan_session = res_bilan
                    sauvegarder_dans_carnet(
                        f"🏁 Bilan Simulateur ({interlocuteur} - {pays})", res_bilan
                    )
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
        if audio_bytes != st.session_state.get("last_audio_bytes"):
            st.session_state.last_audio_bytes = audio_bytes
            nouveau_message_contenu = "🎙️ *(Message vocal envoyé)*"
            contenu_api = [
                types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
            ]
    elif user_msg:
        nouveau_message_contenu = user_msg
        contenu_api = [user_msg]

    if nouveau_message_contenu and contenu_api:
        st.session_state.messages.append(
            {"role": "user", "content": nouveau_message_contenu}
        )

        historique = "\n".join(
            [f"{m['role'].upper()}: {m['content']}" for m in st.session_state.messages]
        )

        system_chat = f"""
        Tu joues le rôle de : {interlocuteur} dans le secteur '{poste}' en {pays} (contexte : {canal}).
        Si l'utilisateur t'envoie un enregistrement audio, comprends ce qu'il a dit en anglais.
        Réponds-lui en restant 100% dans ton personnage en anglais naturel et authentique du pays.
        Puis, à la toute fin de ta réponse, ajoute une séparation '---' suivie d'un court encadré en français :
        **💡 Feedback Coach :** ce que tu as compris (si vocal) + une reformulation plus native + une note de crédibilité sur 10.
        """

        with st.spinner("Ton interlocuteur analyse et rédige sa réponse..."):
            requete = [
                f"Historique :\n{historique}\nDernière intervention de l'utilisateur :"
            ] + contenu_api
            reponse_chat = demander_gemini(requete, instruction_systeme=system_chat)
            if reponse_chat:
                st.session_state.messages.append(
                    {"role": "assistant", "content": reponse_chat}
                )
                if "---" in reponse_chat:
                    feedback_seul = reponse_chat.split("---", 1)[1].strip()
                    sauvegarder_dans_carnet(
                        f"💡 Correction Coach ({pays})", feedback_seul
                    )
                st.rerun()
            else:
                st.session_state.messages.pop()
                st.error("⏳ Micro-coupure côté Google. Renvoie ta réponse !")

# ==========================================
# ONGLET 3 : TRADUCTEUR D'INTENTION
# ==========================================
with tab3:
    intention = st.text_area(
        "Écris en français ce que tu veux vraiment faire passer comme message :",
        placeholder="Ex: Je veux lui dire que son fichier n'est pas clair et qu'il me bloque, mais sans le vexer.",
        height=90,
    )

    if st.button("Traduire en anglais natif", type="primary", use_container_width=True):
        if not intention:
            st.warning("Écris d'abord ton intention en français.")
        else:
            with st.spinner("Calibration culturelle en cours..."):
                prompt_trad = f"""
                Tu es un expert en communication interculturelle ({pays}, secteur : {poste}, canal : {canal}).
                L'utilisateur veut exprimer cette idée en français : "{intention}"
                Propose-lui 3 formulations en anglais parfaitement adaptées aux codes de {pays} (mets chaque phrase anglaise entre guillemets doubles "...") :
                1. **Version Diplomate** (pour préserver la relation et éviter tout conflit)
                2. **Version Directe & Efficace** (claire, professionnelle, droit au but)
                3. **Version Ultra-Native** (comme le dirait un collègue local au quotidien)
                Ajoute une courte explication en français sur le sous-texte culturel de chaque option.
                """
                resultat_trad = demander_gemini(prompt_trad)
                if resultat_trad:
                    st.session_state.derniere_trad = resultat_trad
                    sauvegarder_dans_carnet(
                        f"🧠 Traduction ({intention[:40]}...)", resultat_trad
                    )
                    st.rerun()
                else:
                    st.error(
                        "⏳ Le serveur IA est momentanément surchargé. Réessaie dans quelques secondes !"
                    )

    if "derniere_trad" in st.session_state:
        st.markdown(st.session_state.derniere_trad)
        phrases_trad = extraire_phrases_anglaises(
            st.session_state.derniere_trad, max_phrases=3
        )
        if phrases_trad:
            st.divider()
            st.subheader(f"🔊 Écouter les 3 versions ({pays})")
            labels = ["1️⃣ Diplomate", "2️⃣ Directe & Efficace", "3️⃣ Ultra-Native"]
            for idx, phrase in enumerate(phrases_trad):
                titre = labels[idx] if idx < len(labels) else f"Option {idx + 1}"
                st.caption(f"**{titre} :** *« {phrase} »*")
                audio_fp = generer_audio(phrase, pays)
                if audio_fp:
                    st.audio(audio_fp, format="audio/mp3")

# ==========================================
# ONGLET 4 : MON CARNET PERSISTANT
# ==========================================
with tab4:
    st.subheader("📓 Ton Carnet de Terrain")
    st.caption(
        "Sauvegardé automatiquement sur ton compte — disponible sur ton Mac et ton téléphone."
    )

    if not entrees_carnet:
        st.info(
            "Ton carnet est encore vide. Génère un Kit Terrain, fais un jeu de rôle ou traduis une intention pour le remplir automatiquement !"
        )
    else:
        blocs_texte = [
            f"### {e['categorie']}\n{e['contenu']}" for e in entrees_carnet
        ]
        contenu_export = "# WorkAbroad AI - Fiche Mémo\n\n" + "\n\n---\n\n".join(
            blocs_texte
        )

        col_dl, col_clear = st.columns([2, 1])
        with col_dl:
            st.download_button(
                label="⬇️ Télécharger (.txt)",
                data=contenu_export.encode("utf-8"),
                file_name="workabroad_fiche_memo.txt",
                mime="text/plain;charset=utf-8",
                type="primary",
                use_container_width=True,
            )
        with col_clear:
            if st.button("🗑️ Vider le carnet", use_container_width=True):
                supabase.table("carnet").delete().eq("user_id", user_id).execute()
                st.rerun()

        with st.expander("📋 Ou copier toute ma fiche mémo en 1 clic (idéal sur iPhone)"):
            st.code(contenu_export, language="markdown")

        st.divider()
        for e in entrees_carnet:
            with st.container(border=True):
                st.markdown(f"### {e['categorie']}\n{e['contenu']}")
