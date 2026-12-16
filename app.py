import time
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="WorkAbroad AI", page_icon="🌍", layout="centered")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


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


# --- BARRE LATÉRALE : PROFIL & CONTEXTE ---
with st.sidebar:
    st.header("⚙️ Ton Profil")
    pays = st.selectbox(
        "Pays cible",
        ["États-Unis 🇺🇸", "Royaume-Uni 🇬🇧", "Australie 🇦🇺", "Canada 🇨🇦", "Irlande 🇮🇪"],
    )
    poste = st.text_input(
        "Ton poste / secteur",
        value="Ingénieur / Tech",
        placeholder="Ex: Finance, Marketing, Ingénieur...",
    )
    canal = st.radio(
        "Canal de communication",
        ["Oral / Réunion", "Slack / Teams", "Email professionnel"],
    )
    st.divider()
    st.caption("Propulsé par Gemini • WorkAbroad AI")

# --- EN-TÊTE ---
st.title("🌍 WorkAbroad AI")
st.caption(f"Coach d'anglais pro & codes culturels • **{pays}** ({canal})")

tab1, tab2, tab3 = st.tabs([
    "🎯 Kit Mots-Clés Terrain",
    "💬 Simulateur Chat",
    "🧠 Traducteur d'Intention",
])

# ==========================================
# ONGLET 1 : KIT MOTS-CLÉS TERRAIN
# ==========================================
with tab1:
    st.write("**Besoin d'inspiration pour tester ?** Clique sur un scénario :")
    c1, c2, c3 = st.columns(3)
    if c1.button("📊 Point avec mon manager", use_container_width=True):
        st.session_state.situation_input = "Faire un point d'avancement hebdomadaire avec mon manager et signaler un léger retard."
    if c2.button("🤝 Première réunion client", use_container_width=True):
        st.session_state.situation_input = "Me présenter lors d'un premier appel client et poser des questions sur leurs besoins."
    if c3.button("💰 Négocier un délai", use_container_width=True):
        st.session_state.situation_input = "Expliquer poliment que la deadline est trop courte et proposer un nouveau planning."

    situation = st.text_area(
        "Ou décris ta situation précise :",
        value=st.session_state.get("situation_input", ""),
        placeholder="Ex: Entretien technique, présentation devant l'équipe, apéro après le travail...",
        height=90,
    )

    if st.button("Générer mon kit terrain", type="primary", use_container_width=True):
        if not poste or not situation:
            st.warning("Renseigne ton poste dans le menu à gauche et décris ta situation.")
        else:
            with st.spinner("Analyse des codes locaux en cours..."):
                prompt_kit = f"""
                Tu es un coach expert en anglais professionnel pour expatriés.
                Pays : {pays} | Poste : {poste} | Canal : {canal} | Situation : {situation}
                Donne uniquement :
                1. 5 mots-clés ou expressions idiomatiques indispensables sur le terrain (adaptés au canal '{canal}').
                2. Pour chaque expression : traduction réelle, quand l'utiliser, et un exemple concret.
                3. L'erreur culturelle n°1 à éviter absolument dans ce pays.
                """
                resultat = demander_gemini(prompt_kit)
                if resultat:
                    st.markdown(resultat)
                else:
                    st.error("⏳ Le serveur Google est momentanément surchargé. Clique à nouveau dans quelques secondes !")

# ==========================================
# ONGLET 2 : SIMULATEUR CHAT EN CONTINU
# ==========================================
with tab2:
    col_role, col_reset = st.columns([3, 1])
    with col_role:
        interlocuteur = st.selectbox(
            "Ton interlocuteur :",
            [
                "Un manager direct et pressé",
                "Un recruteur en entretien d'embauche",
                "Un client exigeant",
                "Un collègue lors d'un point d'équipe",
            ],
        )
    with col_reset:
        st.write("")
        st.write("")
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    chat_box = st.container(height=400)
    with chat_box:
        if not st.session_state.messages:
            st.info(
                f"Écris ta première phrase en anglais ci-dessous pour lancer le jeu de rôle avec **{interlocuteur.lower()}** ({pays})."
            )
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if user_msg := st.chat_input("Écris ta réponse en anglais ici..."):
        st.session_state.messages.append({"role": "user", "content": user_msg})
        with chat_box:
            with st.chat_message("user"):
                st.markdown(user_msg)

            historique = "\n".join(
                [f"{m['role'].upper()}: {m['content']}" for m in st.session_state.messages]
            )

            system_chat = f"""
            Tu joues le rôle de : {interlocuteur} dans le secteur '{poste}' en {pays} (contexte : {canal}).
            Réponds à l'utilisateur en restant 100% dans ton personnage en anglais naturel et authentique du pays.
            Puis, à la toute fin de ta réponse, ajoute une séparation '---' suivie d'un court encadré en français :
            **💡 Feedback Coach :** une reformulation plus native de sa phrase + une note de crédibilité sur 10.
            """

            with st.chat_message("assistant"):
                with st.spinner("Ton interlocuteur rédige sa réponse..."):
                    reponse_chat = demander_gemini(
                        f"Historique de la conversation :\n{historique}",
                        instruction_systeme=system_chat,
                    )
                    if reponse_chat:
                        st.markdown(reponse_chat)
                        st.session_state.messages.append({"role": "assistant", "content": reponse_chat})
                    else:
                        st.session_state.messages.pop()
                        st.error("⏳ Micro-coupure côté Google. Renvoie ton message !")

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
                Propose-lui 3 formulations en anglais parfaitement adaptées aux codes de {pays} :
                1. **Version Diplomate** (pour préserver la relation et éviter tout conflit)
                2. **Version Directe & Efficace** (claire, professionnelle, droit au but)
                3. **Version Ultra-Native** (comme le dirait un collègue local au quotidien)
                Ajoute une courte explication en français sur le sous-texte culturel de chaque option.
                """
                resultat_trad = demander_gemini(prompt_trad)
                if resultat_trad:
                    st.markdown(resultat_trad)
                else:
                    st.error("⏳ Le serveur Google est momentanément surchargé. Réessaie dans quelques secondes !")
