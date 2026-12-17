import io
import streamlit as st
from gtts import gTTS

st.set_page_config(page_title="WorkAbroad", page_icon="🌍", layout="centered", initial_sidebar_state="expanded")

defaults = {
    "theme": "dark", "favoris": [], "quiz_idx": 0, "quiz_score": 0,
    "pays": "États-Unis 🇺🇸", "mode_vue": "📚 Phrases Terrain"
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

if st.session_state.theme == "light":
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background-color: #FFFFFF !important; color: #0F172A !important;}
    [data-testid="stSidebar"] {background-color: #F8FAFC !important; border-right: 1px solid #E2E8F0 !important;}
    [data-testid="stVerticalBlockBorderWrapper"] {background-color: #F8FAFC !important; border-color: #E2E8F0 !important; border-radius: 14px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 14px !important;}
    </style>""", unsafe_allow_html=True)
else:
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background-color: #0D1117 !important; color: #F1F5F9 !important;}
    [data-testid="stSidebar"] {background-color: #161B22 !important; border-right: 1px solid #21262D !important;}
    [data-testid="stVerticalBlockBorderWrapper"] {background-color: #161B22 !important; border-color: #30363D !important; border-radius: 14px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 14px !important;}
    </style>""", unsafe_allow_html=True)

ACCENTS = {"États-Unis 🇺🇸": "com", "Royaume-Uni 🇬🇧": "co.uk", "Australie 🇦🇺": "com.au", "Canada 🇨🇦": "ca"}

def generer_audio(texte, pays):
    try:
        tts = gTTS(text=texte, lang="en", tld=ACCENTS.get(pays, "com"))
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp
    except Exception:
        return None

SITUATIONS = {
    "Signaler un retard": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "Heads up, this is running slightly behind schedule. I'll share an updated ETA by EOD.", "fr": "Petit point : ça prend un léger retard. Je t'envoie la nouvelle heure estimée avant la fin de la journée.", "code": "Aux US, on prévient tôt et on donne toujours une solution ou une nouvelle deadline."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "I'm afraid this may slip slightly. Would you mind if we pushed the review to tomorrow morning?", "fr": "Je crains que ça ne prenne un peu de retard. Est-ce que ça te va si on décale à demain matin ?", "code": "Au UK, on adoucit toujours les mauvaises nouvelles avec 'I'm afraid' ou 'slightly'."},
        {"pays": "Australie 🇦🇺", "ton": "Décontracté", "en": "No drama, just flagging we're a bit behind on this one. I'll have it sorted by tomorrow.", "fr": "Pas de souci, je signale juste qu'on a un peu de retard sur ce point. Ce sera réglé demain.", "code": "En Australie, le ton est direct mais détendu ('no drama', 'sorted')."},
    ],
    "Négocier une deadline": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "To deliver quality work, I'd suggest pushing this to Friday. Does that work with your timeline?", "fr": "Pour livrer un travail propre, je propose de décaler à vendredi. Ça colle avec ton planning ?", "code": "Justifie toujours le délai par la qualité ou les priorités, pas par la fatigue."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "Given the current priorities, it might be a bit tight to wrap this up by Wednesday.", "fr": "Vu les priorités actuelles, ça risque d'être un peu juste de boucler ça pour mercredi.", "code": "Dire 'it might be a bit tight' signifie clairement 'c'est impossible dans ce délai'."},
        {"pays": "Canada 🇨🇦", "ton": "Diplomate", "en": "Thanks for sending this over. I'd love to give it proper focus—could we aim for Thursday instead?", "fr": "Merci pour l'envoi. J'aimerais bien m'y consacrer à fond — on peut viser jeudi plutôt ?", "code": "Au Canada, on commence presque toujours par un remerciement positif."},
    ],
    "Demander une précision en réunion": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "Just to make sure we're aligned, what are the top two priorities here?", "fr": "Juste pour être sûr qu'on est alignés, quelles sont les deux priorités ici ?", "code": "'Make sure we're aligned' est la formule reine des réunions US."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "Sorry to jump in, could we just double-check the next steps on that point?", "fr": "Désolé d'interrompre, est-ce qu'on peut juste vérifier les prochaines étapes sur ce point ?", "code": "'Sorry to jump in' permet de couper la parole poliment."},
        {"pays": "Australie 🇦🇺", "ton": "Décontracté", "en": "Quick one—what does success look like for this sprint?", "fr": "Question rapide — c'est quoi l'objectif réussi pour ce sprint ?", "code": "Direct, efficace et sans formalisme inutile."},
    ],
    "Relancer un mail sans réponse": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "Bumping this to the top of your inbox in case it got buried. Any thoughts?", "fr": "Je remonte ce mail en haut de ta boîte au cas où il se serait perdu. T'en penses quoi ?", "code": "Très courant et jamais perçu comme agressif aux US."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "Just checking in gently on my previous email whenever you have a moment.", "fr": "Je viens juste prendre des nouvelles de mon mail précédent quand tu auras un moment.", "code": "Poli, patient, zéro pression directe."},
        {"pays": "Canada 🇨🇦", "ton": "Diplomate", "en": "Hope your week is going well! Just following up on this when you get a chance.", "fr": "J'espère que ta semaine se passe bien ! Je relance juste à l'occasion.", "code": "Toujours une petite phrase conviviale avant la relance."},
    ],
}

DECODEUR = {
    "circle back": ("Revenir sur un sujet plus tard.", "Let's circle back on this tomorrow morning."),
    "bandwidth": ("Temps ou capacité disponible pour prendre une tâche.", "I don't have the bandwidth for this right now."),
    "eod": ("End Of Day : avant la fin de la journée de travail.", "I'll send the file over by EOD."),
    "touch base": ("Faire un point rapide (oral ou écrit).", "Let's touch base on Friday to check progress."),
    "loop in": ("Ajouter quelqu'un dans la boucle (email ou réunion).", "I'll loop Sarah in so she's aware."),
    "take this offline": ("En discuter à part après la réunion pour ne pas bloquer le groupe.", "Good point—let's take this offline after the call."),
    "heads up": ("Alerte rapide / prévenir à l'avance.", "Just a quick heads up, the meeting moved to 3 PM."),
    "asap": ("As Soon As Possible (dès que possible).", "Could you review this ASAP?"),
}
with st.sidebar:
    st.markdown("## 🌍 WorkAbroad")
    st.caption("Guide de poche anglais pro • Sans IA")
    st.divider()
    for page in ["📚 Phrases Terrain", "🔎 Décodeur Pro", "🎯 Quiz Express", f"⭐ Favoris ({len(st.session_state.favoris)})"]:
        if st.button(page, key=f"nav_{page}", use_container_width=True):
            st.session_state.mode_vue = page.split(" (")[0]
            st.rerun()
    st.divider()
    st.session_state.pays = st.selectbox("Accent audio :", list(ACCENTS.keys()), index=list(ACCENTS.keys()).index(st.session_state.pays))
    clair = st.toggle("☀️ Mode Clair" if st.session_state.theme == "light" else "🌙 Mode Sombre", value=(st.session_state.theme == "light"))
    if ("light" if clair else "dark") != st.session_state.theme:
        st.session_state.theme = "light" if clair else "dark"
        st.rerun()
    st.divider()
    st.caption("🔒 **0 donnée envoyée** vers une IA externe.")

vue = st.session_state.mode_vue
pays = st.session_state.pays

if vue == "📚 Phrases Terrain":
    st.title("📚 Phrases prêtes à copier")
    st.caption("Choisis une situation et récupère la formulation adaptée au pays.")
    sit_choisie = st.selectbox("Quelle est ta situation ?", list(SITUATIONS.keys()))
    filtre_pays = st.multiselect("Filtrer par pays :", list(ACCENTS.keys()), default=list(ACCENTS.keys()))

    for idx, item in enumerate(SITUATIONS[sit_choisie]):
        if item["pays"] in filtre_pays:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                c1.markdown(f"**{item['pays']}** • *{item['ton']}*")
                st.markdown(f"#### \"{item['en']}\"")
                st.write(f"🇫🇷 {item['fr']}")
                st.info(f"💡 **Code culturel :** {item['code']}")
                b1, b2 = st.columns([1.2, 1.4])
                if b1.button("🔊 Écouter", key=f"aud_{sit_choisie}_{idx}"):
                    aud = generer_audio(item["en"], item["pays"])
                    if aud:
                        st.audio(aud, format="audio/mp3")
                if b2.button("⭐ Ajouter aux favoris", key=f"fav_{sit_choisie}_{idx}"):
                    if item not in st.session_state.favoris:
                        st.session_state.favoris.append(item)
                        st.toast("Ajouté aux favoris !")
                        st.rerun()

elif vue == "🔎 Décodeur Pro":
    st.title("🔎 Décodeur d'expressions pro")
    st.caption("Tape un mot entendu en réunion ou vu sur Slack/Teams.")
    req = st.text_input("Expression à chercher :", placeholder="Ex: bandwidth, circle back, EOD, loop in...")
    resultats = {k: v for k, v in DECODEUR.items() if not req or req.lower().strip() in k or req.lower().strip() in v[0].lower()}
    if not resultats:
        st.warning("Expression introuvable dans la base locale.")
    else:
        for k, (sens, ex) in resultats.items():
            with st.container(border=True):
                st.markdown(f"### `{k}`")
                st.write(f"**Sens :** {sens}")
                st.write(f"**Exemple :** *\"{ex}\"*")
                if st.button("🔊 Écouter", key=f"dec_aud_{k}"):
                    aud = generer_audio(ex, pays)
                    if aud:
                        st.audio(aud, format="audio/mp3")
elif vue == "🎯 Quiz Express":
    st.title("🎯 Quiz Express")
    st.caption("Teste tes réflexes d'anglais pro en 30 secondes.")
    questions = [
        ("Que signifie « I don't have the bandwidth » ?", ["Je n'ai pas assez de temps/capacité", "Mon Wi-Fi est lent", "Je suis en congé"], "Je n'ai pas assez de temps/capacité"),
        ("Que signifie « Let's take this offline » ?", ["Couper internet", "En discuter à part après la réunion", "Annuler le projet"], "En discuter à part après la réunion"),
        ("Au UK, que veut dire « It might be a bit tight » ?", ["C'est trop cher", "C'est quasiment impossible dans ce délai", "C'est validé"], "C'est quasiment impossible dans ce délai"),
        ("Que signifie « EOD » dans un mail pro ?", ["End Of Day", "Every Other Day", "Email On Demand"], "End Of Day"),
    ]
    idx = st.session_state.quiz_idx
    if idx < len(questions):
        q, opts, bonne = questions[idx]
        st.progress(idx / len(questions))
        with st.container(border=True):
            st.markdown(f"### Question {idx + 1} / {len(questions)}")
            st.write(q)
            choix = st.radio("Ta réponse :", opts, key=f"q_radio_{idx}")
            if st.button("Valider", type="primary", key=f"q_val_{idx}"):
                if choix == bonne:
                    st.session_state.quiz_score += 1
                    st.toast("✅ Bonne réponse !")
                else:
                    st.toast(f"❌ Réponse attendue : {bonne}")
                st.session_state.quiz_idx += 1
                st.rerun()
    else:
        st.success(f"Terminé ! Ton score : **{st.session_state.quiz_score} / {len(questions)}**")
        if st.button("🔄 Recommencer", type="primary"):
            st.session_state.quiz_idx = 0
            st.session_state.quiz_score = 0
            st.rerun()

elif vue == "⭐ Favoris":
    st.title("⭐ Mes Favoris")
    if not st.session_state.favoris:
        st.info("Tu n'as encore aucune phrase en favori. Ajoutes-en depuis **📚 Phrases Terrain** !")
    else:
        export = "\n\n".join([f"{f['pays']} ({f['ton']})\n\"{f['en']}\"\n{f['fr']}" for f in st.session_state.favoris])
        st.download_button("⬇️ Télécharger mes favoris (.txt)", export.encode("utf-8"), "workabroad_favoris.txt", "text/plain", type="primary", use_container_width=True)
        for i, fav in enumerate(st.session_state.favoris):
            with st.container(border=True):
                st.markdown(f"**{fav['pays']}** • *{fav['ton']}*")
                st.markdown(f"#### \"{fav['en']}\"")
                st.write(f"🇫🇷 {fav['fr']}")
                if st.button("🗑️ Retirer", key=f"rem_fav_{i}"):
                    st.session_state.favoris.pop(i)
                    st.rerun()
