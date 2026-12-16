import streamlit as st
from google import genai
from google.genai import types

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(page_title="WorkAbroad AI", page_icon="🌍", layout="centered")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
MODEL_ID = "gemini-3.5-flash-lite"

# --- EN-TÊTE DE L'APPLICATION ---
st.title("🌍 WorkAbroad AI")
st.caption("L'anglais pro du terrain pour réussir ton job ou ton stage à l'étranger.")

# --- PARAMÈTRES UTILISATEUR ---
col1, col2 = st.columns(2)
with col1:
    pays = st.selectbox("Pays / Culture pro", ["États-Unis", "Royaume-Uni", "Canada", "Australie", "International (Tech)"])
with col2:
    secteur = st.text_input("Ton poste ou secteur", placeholder="Ex: Développeur, Serveur, Finance...")

# --- DEUX ONGLETS : KIT TERRAIN & SIMULATEUR ---
tab1, tab2 = st.tabs(["🎯 Kit Mots-Clés Terrain", "🎙️ Simulateur de Situation"])

with tab1:
    situation = st.text_area(
        "Quelle situation prépares-tu ?",
        placeholder="Ex: Première réunion d'équipe avec mon manager, ou gérer un client pressé..."
    )

    if st.button("Générer mon kit de survie", type="primary"):
        if not secteur or not situation:
            st.warning("Renseigne ton poste et ta situation juste au-dessus !")
        else:
            with st.spinner("Analyse des codes culturels et du vocabulaire..."):
                prompt_kit = f"""
                Tu es un coach expert en anglais professionnel pour expatriés.
                Pays : {pays} | Poste : {secteur}
                Donne uniquement :
                1. 5 expressions idiomatiques indispensables sur le terrain (pas d'anglais scolaire).
                2. Pour chaque expression : traduction réelle, quand l'utiliser, et un exemple concret au travail.
                3. L'erreur culturelle n°1 à éviter dans ce pays.
                Sois direct, structuré et ultra-pratique.
                """
                response = client.models.generate_content(
                    model=MODEL_ID,
                    contents=situation,
                    config=types.GenerateContentConfig(system_instruction=prompt_kit),
                )
                st.markdown(response.text)

with tab2:
    st.write("Entraîne-toi en conditions réelles. Écris une phrase en anglais comme au travail :")
    message_user = st.text_input("Ta phrase en anglais :", placeholder="Ex: Hello boss, I finished the work you asked me yesterday.")

    if st.button("Tester ma phrase"):
        if not message_user:
            st.warning("Écris d'abord une phrase en anglais.")
        else:
            with st.spinner("Ton coach analyse ta formulation..."):
                prompt_simu = f"""
                Tu es un collègue natif bienveillant travaillant en {pays} dans le secteur : {secteur}.
                L'utilisateur t'écrit une phrase en anglais professionnel.
                Réponds en 3 parties courtes :
                1. **Réponse naturelle :** Comment un natif répondrait dans la vraie vie.
                2. **Version plus pro / native :** Comment reformuler sa phrase pour sonner naturel et crédible.
                3. **Conseil rapide :** Pourquoi cette reformulation est meilleure (ton, vocabulaire, culture).
                """
                response = client.models.generate_content(
                    model=MODEL_ID,
                    contents=message_user,
                    config=types.GenerateContentConfig(system_instruction=prompt_simu),
                )
                st.markdown(response.text)