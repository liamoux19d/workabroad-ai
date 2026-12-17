import io
import streamlit as st
from gtts import gTTS
from supabase import create_client, Client

st.set_page_config(page_title="WorkAbroad", page_icon="🌍", layout="centered", initial_sidebar_state="collapsed")

defaults = {
    "theme": "dark", "user": None, "favoris_local": [], "quiz_idx": 0, "quiz_score": 0,
    "pays": "États-Unis 🇺🇸", "mode_vue": "🏠 Accueil", "plan_beta": "Starter",
    "notif_toast": True, "mfa_factors": []
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

if st.session_state.theme == "light":
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #F8FAFC !important; color: #1E293B !important;
        background-image: radial-gradient(circle at 80% 0%, rgba(15, 118, 110, 0.07), transparent 45%),
                          radial-gradient(circle at 15% 20%, rgba(180, 83, 9, 0.05), transparent 40%) !important;
    }
    .main .block-container {padding-bottom: 96px !important; position: relative; z-index: 2;}
    [data-testid="stSidebar"] {background-color: #FFFFFF !important; border-right: 1px solid #E2E8F0 !important;}
    .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3 {color: #1E293B !important;}
    [data-testid="stVerticalBlockBorderWrapper"] {background-color: rgba(255,255,255,0.92) !important; border: 1px solid #E2E8F0 !important; border-radius: 16px !important;}
    input, textarea, select, [data-baseweb="select"] > div {background-color: #FFFFFF !important; color: #1E293B !important; border-color: #CBD5E1 !important; border-radius: 12px !important;}
    button[kind="primary"] {background-color: #1E293B !important; border: none !important; border-radius: 14px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
    button[kind="secondary"] {background-color: #FFFFFF !important; color: #1E293B !important; border: 1px solid #CBD5E1 !important; border-radius: 14px !important;}
    .plan-starter {border: 1.5px solid #64748B !important; border-radius: 16px; padding: 16px; background: #FFFFFF;}
    .plan-pro {border: 1.5px solid #0F766E !important; border-radius: 16px; padding: 16px; background: #F0FDFA;}
    .plan-team {border: 1.5px solid #B45309 !important; border-radius: 16px; padding: 16px; background: #FFFBEB;}
    .slide-card {min-width: 270px; max-width: 285px; scroll-snap-align: start; border: 1px solid #E2E8F0; border-radius: 16px; padding: 16px; background: rgba(255,255,255,0.95); transition: transform 0.2s ease;}
    .slide-card:hover {transform: translateY(-3px);}
    div[data-testid="stMainBlockContainer"] div[data-testid="stHorizontalBlock"]:last-child {
        position: fixed !important; bottom: 0 !important; left: 0 !important; right: 0 !important; width: 100% !important;
        z-index: 9999 !important; padding: 10px 16px !important; backdrop-filter: blur(14px) !important;
        background: rgba(255, 255, 255, 0.95) !important; border-top: 1px solid #E2E8F0 !important;
        box-shadow: 0 -4px 20px rgba(15, 23, 42, 0.06) !important;
    }
    </style>""", unsafe_allow_html=True)
else:
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #0E1117 !important; color: #E2E8F0 !important;
        background-image: radial-gradient(circle at 85% 0%, rgba(20, 184, 166, 0.08), transparent 45%),
                          radial-gradient(circle at 15% 15%, rgba(217, 119, 6, 0.06), transparent 40%) !important;
    }
    .main .block-container {padding-bottom: 96px !important; position: relative; z-index: 2;}
    [data-testid="stSidebar"] {background-color: #151922 !important; border-right: 1px solid #262D3D !important;}
    .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3 {color: #E2E8F0 !important;}
    [data-testid="stVerticalBlockBorderWrapper"] {background-color: rgba(21,25,34,0.92) !important; border: 1px solid #262D3D !important; border-radius: 16px !important;}
    input, textarea, select, [data-baseweb="select"] > div {background-color: #151922 !important; color: #E2E8F0 !important; border-color: #262D3D !important; border-radius: 12px !important;}
    button[kind="primary"] {background-color: #E2E8F0 !important; border: none !important; border-radius: 14px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #0E1117 !important;}
    button[kind="secondary"] {background-color: #151922 !important; color: #E2E8F0 !important; border: 1px solid #262D3D !important; border-radius: 14px !important;}
    .plan-starter {border: 1.5px solid #475569 !important; border-radius: 16px; padding: 16px; background: #151922;}
    .plan-pro {border: 1.5px solid #14B8A6 !important; border-radius: 16px; padding: 16px; background: #112224;}
    .plan-team {border: 1.5px solid #D97706 !important; border-radius: 16px; padding: 16px; background: #221B11;}
    .slide-card {min-width: 270px; max-width: 285px; scroll-snap-align: start; border: 1px solid #262D3D; border-radius: 16px; padding: 16px; background: rgba(21,25,34,0.95); transition: transform 0.2s ease;}
    .slide-card:hover {transform: translateY(-3px);}
    div[data-testid="stMainBlockContainer"] div[data-testid="stHorizontalBlock"]:last-child {
        position: fixed !important; bottom: 0 !important; left: 0 !important; right: 0 !important; width: 100% !important;
        z-index: 9999 !important; padding: 10px 16px !important; backdrop-filter: blur(14px) !important;
        background: rgba(14, 17, 23, 0.95) !important; border-top: 1px solid #262D3D !important;
        box-shadow: 0 -4px 20px rgba(0, 0, 0, 0.35) !important;
    }
    </style>""", unsafe_allow_html=True)

st.markdown("""<style>
.slides-track {display: flex; gap: 14px; overflow-x: auto; scroll-snap-type: x mandatory; padding-bottom: 10px;}
.wa-pill {display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 600; border: 1px solid rgba(148,163,184,0.3); margin-bottom: 8px;}
</style>""", unsafe_allow_html=True)

@st.cache_resource
def init_supabase() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

supabase = init_supabase()

ACCENTS = {
    "États-Unis 🇺🇸": "com",
    "Royaume-Uni 🇬🇧": "co.uk",
    "Australie 🇦🇺": "com.au",
    "Canada 🇨🇦": "ca",
    "Irlande 🇮🇪": "ie",
    "Nouvelle-Zélande 🇳🇿": "co.nz",
}

def notifier(msg):
    if st.session_state.notif_toast:
        st.toast(msg)

def generer_audio(texte, pays):
    try:
        tts = gTTS(text=texte, lang="en", tld=ACCENTS.get(pays, "com"))
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp
    except Exception:
        return None

def lire_favoris():
    if st.session_state.user:
        try:
            data = supabase.table("carnet").select("*").eq("user_id", st.session_state.user.id).order("id", desc=True).execute().data or []
            return [{"id": d.get("id"), "categorie": d.get("categorie", ""), "contenu": d.get("contenu", "")} for d in data]
        except Exception:
            pass
    return st.session_state.favoris_local

def sauver_favori(titre, texte):
    if st.session_state.user:
        try:
            supabase.table("carnet").insert({"user_id": st.session_state.user.id, "categorie": titre, "contenu": texte}).execute()
            return
        except Exception:
            pass
    st.session_state.favoris_local.insert(0, {"categorie": titre, "contenu": texte})

def supprimer_favori(item):
    if st.session_state.user and item.get("id"):
        try:
            supabase.table("carnet").delete().eq("id", item["id"]).execute()
            return
        except Exception:
            pass
    st.session_state.favoris_local = [x for x in st.session_state.favoris_local if x != item]

def rafraichir_mfa():
    try:
        res = supabase.auth.mfa.list_factors()
        st.session_state.mfa_factors = getattr(res, "totp", []) or []
    except Exception:
        st.session_state.mfa_factors = []

SITUATIONS = {
    "Signaler un retard": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "Heads up, this is running slightly behind schedule. I'll share an updated ETA by EOD.", "fr": "Petit point : ça prend un léger retard. Je t'envoie la nouvelle heure estimée avant la fin de la journée.", "code": "Aux US, on prévient tôt et on donne toujours une nouvelle deadline."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "I'm afraid this may slip slightly. Would you mind if we pushed the review to tomorrow morning?", "fr": "Je crains que ça ne prenne un peu de retard. Ça te va si on décale à demain matin ?", "code": "Au UK, on adoucit toujours les mauvaises nouvelles avec 'I'm afraid'."},
        {"pays": "Australie 🇦🇺", "ton": "Décontracté", "en": "No drama, just flagging we're a bit behind on this one. I'll have it sorted by tomorrow.", "fr": "Pas de souci, je signale juste qu'on a un peu de retard. Ce sera réglé demain.", "code": "En Australie, le ton est direct mais détendu ('no drama', 'sorted')."},
        {"pays": "Canada 🇨🇦", "ton": "Diplomate", "en": "Thanks for your patience—this is taking a bit longer than expected. I'll update you tomorrow.", "fr": "Merci pour ta patience — ça prend un peu plus de temps que prévu. Je te tiens au courant demain.", "code": "Toujours remercier avant d'annoncer le décalage."},
        {"pays": "Irlande 🇮🇪", "ton": "Chaleureux", "en": "Just to let you know, we're a tiny bit behind on this. I'll get it over to you first thing tomorrow.", "fr": "Juste pour te dire qu'on est un tout petit peu en retard. Je te l'envoie dès demain matin.", "code": "Ton très convivial et direct en Irlande."},
        {"pays": "Nouvelle-Zélande 🇳🇿", "ton": "Décontracté", "en": "Sweet as, just flagging a slight delay on my end. Should be ready tomorrow arvo.", "fr": "Tout roule, je signale juste un petit délai de mon côté. Ce sera prêt demain après-midi.", "code": "'Arvo' = afternoon, 'Sweet as' = pas de souci / super."},
    ],
    "Négocier une deadline": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "To deliver quality work, I'd suggest pushing this to Friday. Does that work with your timeline?", "fr": "Pour livrer un travail propre, je propose de décaler à vendredi. Ça colle avec ton planning ?", "code": "Justifie toujours le délai par la qualité ou les priorités."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "Given the current priorities, it might be a bit tight to wrap this up by Wednesday.", "fr": "Vu les priorités actuelles, ça risque d'être un peu juste de boucler ça pour mercredi.", "code": "Dire 'it might be a bit tight' signifie clairement 'c'est impossible'."},
        {"pays": "Canada 🇨🇦", "ton": "Diplomate", "en": "Thanks for sending this over. I'd love to give it proper focus—could we aim for Thursday instead?", "fr": "Merci pour l'envoi. J'aimerais m'y consacrer à fond — on peut viser jeudi plutôt ?", "code": "Au Canada, on commence par une note positive."},
    ],
    "Demander une précision en réunion": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "Just to make sure we're aligned, what are the top two priorities here?", "fr": "Pour être sûr qu'on est alignés, quelles sont les deux priorités ici ?", "code": "'Make sure we're aligned' est la formule reine des réunions US."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "Sorry to jump in, could we just double-check the next steps on that point?", "fr": "Désolé d'interrompre, peut-on vérifier les prochaines étapes sur ce point ?", "code": "'Sorry to jump in' permet de couper la parole poliment."},
        {"pays": "Irlande 🇮🇪", "ton": "Chaleureux", "en": "Quick question if you don't mind—who's taking the lead on this part?", "fr": "Petite question si ça ne te dérange pas — qui gère cette partie ?", "code": "Poli et naturel pour clarifier les rôles."},
    ],
}

DECODEUR = {
    "circle back": ("Revenir sur un sujet plus tard.", "Let's circle back on this tomorrow morning."),
    "bandwidth": ("Temps ou capacité disponible pour prendre une tâche.", "I don't have the bandwidth for this right now."),
    "eod": ("End Of Day : avant la fin de la journée de travail.", "I'll send the file over by EOD."),
    "touch base": ("Faire un point rapide (oral ou écrit).", "Let's touch base on Friday to check progress."),
    "loop in": ("Ajouter quelqu'un dans la boucle.", "I'll loop Sarah in so she's aware."),
    "take this offline": ("En discuter à part après la réunion.", "Good point—let's take this offline after the call."),
    "arvo": ("Après-midi (Australie / Nouvelle-Zélande).", "I'll send it through this arvo."),
    "sweet as": ("Parfait / pas de souci (NZ / Australie).", "Sweet as, thanks for sorting that out!"),
}
favoris = lire_favoris()

with st.sidebar:
    st.markdown("### 🌍 WorkAbroad")
    st.caption("Guide anglais pro • `BÊTA`")
    st.session_state.pays = st.selectbox("Pays / Accent :", list(ACCENTS.keys()), index=list(ACCENTS.keys()).index(st.session_state.pays), key="side_pays")
    clair = st.toggle("☀️ Mode Clair" if st.session_state.theme == "light" else "🌙 Mode Sombre", value=(st.session_state.theme == "light"), key="side_theme")
    if ("light" if clair else "dark") != st.session_state.theme:
        st.session_state.theme = "light" if clair else "dark"
        st.rerun()
    st.divider()
    st.caption(f"Plan : **{st.session_state.plan_beta}**")
    st.caption("🟢 Connecté" if st.session_state.user else "⚪ Mode invité")

vue = st.session_state.mode_vue
pays = st.session_state.pays

if vue == "🏠 Accueil":
    st.markdown(f"<span class='wa-pill'>100% Sans IA • {pays}</span>", unsafe_allow_html=True)
    st.title("🌍 WorkAbroad")
    st.caption("Phrases prêtes à l'emploi & codes culturels • Glisse les cartes →")

    slides_html = "<div class='slides-track'>"
    for sit_nom, liste_p in SITUATIONS.items():
        premier = next((x for x in liste_p if x["pays"] == pays), liste_p[0])
        slides_html += (
            f"<div class='slide-card'>"
            f"<div style='font-size:0.78rem; opacity:0.72;'>{sit_nom} • {premier['pays']}</div>"
            f"<div style='font-weight:700; margin:8px 0; font-size:0.98rem;'>\"{premier['en']}\"</div>"
            f"<div style='font-size:0.85rem; opacity:0.85;'>{premier['fr']}</div>"
            f"</div>"
        )
    slides_html += "</div>"
    st.markdown(slides_html, unsafe_allow_html=True)

    st.markdown("### Accès rapide")
    c1, c2 = st.columns(2)
    if c1.button("📚 Toutes les phrases", type="primary", key="home_go_phrases", use_container_width=True):
        st.session_state.mode_vue = "📚 Phrases"
        st.rerun()
    if c2.button("🔎 Décodeur pro", key="home_go_dec", use_container_width=True):
        st.session_state.mode_vue = "🔎 Décodeur"
        st.rerun()

elif vue == "📚 Phrases":
    st.title("📚 Phrases prêtes à copier")
    sit_choisie = st.selectbox("Situation :", list(SITUATIONS.keys()), key="sit_sel")
    afficher_tous = st.toggle("Afficher les 6 pays", value=True, key="show_all_countries")
    items = SITUATIONS[sit_choisie] if afficher_tous else [x for x in SITUATIONS[sit_choisie] if x["pays"] == pays]
    for idx, item in enumerate(items):
        with st.container(border=True):
            st.markdown(f"<span class='wa-pill'>{item['pays']} • {item['ton']}</span>", unsafe_allow_html=True)
            st.markdown(f"#### \"{item['en']}\"")
            st.write(f"🇫🇷 {item['fr']}")
            st.info(f"💡 {item['code']}")
            b1, b2 = st.columns([1.2, 1.4])
            if b1.button("🔊 Écouter", key=f"aud_{sit_choisie}_{idx}"):
                aud = generer_audio(item["en"], item["pays"])
                if aud:
                    st.audio(aud, format="audio/mp3")
            if b2.button("⭐ Sauver", key=f"fav_{sit_choisie}_{idx}"):
                sauver_favori(f"{item['pays']} • {sit_choisie}", f"\"{item['en']}\"\n\n🇫🇷 {item['fr']}")
                notifier("Ajouté aux favoris !")
                st.rerun()

elif vue == "🔎 Décodeur":
    st.title("🔎 Décodeur pro")
    req = st.text_input("Expression :", placeholder="Ex: bandwidth, circle back, EOD, arvo...", key="dec_input")
    for k, (sens, ex) in DECODEUR.items():
        if not req or req.lower().strip() in k or req.lower().strip() in sens.lower():
            with st.container(border=True):
                st.markdown(f"### `{k}`")
                st.write(f"**Sens :** {sens}")
                st.write(f"**Exemple :** *\"{ex}\"*")
                if st.button("🔊 Écouter", key=f"dec_aud_{k}"):
                    aud = generer_audio(ex, pays)
                    if aud:
                        st.audio(aud, format="audio/mp3")
elif vue == "🎯 Quiz":
    st.title("🎯 Quiz Express")
    questions = [
        ("« I don't have the bandwidth » signifie :", ["Pas assez de temps/capacité", "Wi-Fi lent", "En congé"], "Pas assez de temps/capacité"),
        ("« Let's take this offline » signifie :", ["Couper internet", "En discuter à part après l'appel", "Annuler"], "En discuter à part après l'appel"),
        ("Au UK, « It might be a bit tight » veut dire :", ["Trop cher", "Quasiment impossible dans ce délai", "Validé"], "Quasiment impossible dans ce délai"),
    ]
    idx = st.session_state.quiz_idx
    if idx < len(questions):
        q, opts, bonne = questions[idx]
        with st.container(border=True):
            st.markdown(f"### Question {idx + 1} / {len(questions)}")
            st.write(q)
            choix = st.radio("Réponse :", opts, key=f"q_radio_{idx}")
            if st.button("Valider", type="primary", key=f"q_val_{idx}"):
                if choix == bonne:
                    st.session_state.quiz_score += 1
                    notifier("✅ Bonne réponse !")
                else:
                    notifier(f"❌ Attendu : {bonne}")
                st.session_state.quiz_idx += 1
                st.rerun()
    else:
        st.success(f"Score : **{st.session_state.quiz_score} / {len(questions)}**")
        if st.button("🔄 Recommencer", type="primary", key="q_reset"):
            st.session_state.quiz_idx = 0
            st.session_state.quiz_score = 0
            st.rerun()

elif vue == "⭐ Favoris":
    st.title("⭐ Favoris")
    if not favoris:
        st.info("Aucun favori enregistré pour l'instant.")
    else:
        export = "\n\n---\n\n".join([f"### {f['categorie']}\n{f['contenu']}" for f in favoris])
        st.download_button("⬇️ Exporter (.txt)", export.encode("utf-8"), "workabroad_favoris.txt", "text/plain", type="primary", use_container_width=True)
        for i, fav in enumerate(favoris):
            with st.container(border=True):
                st.markdown(f"**{fav['categorie']}**")
                st.markdown(fav["contenu"])
                if st.button("🗑️ Retirer", key=f"rem_fav_{i}"):
                    supprimer_favori(fav)
                    st.rerun()

elif vue == "💎 Plans":
    st.title("💎 Plans Bêta")
    st.caption(f"Plan actif : **{st.session_state.plan_beta}**")
    col_f, col_p, col_t = st.columns(3)
    with col_f:
        st.markdown("<div class='plan-starter'><h3>Starter</h3><p><b>0 € / mois</b></p><p style='font-size:0.84rem;'>Phrases, Décodeur & Quiz • 6 pays</p></div>", unsafe_allow_html=True)
        if st.button("Choisir Starter", key="p_st", use_container_width=True):
            st.session_state.plan_beta = "Starter"
            notifier("Plan Starter activé")
            st.rerun()
    with col_p:
        st.markdown("<div class='plan-pro'><h3>Expat Pro</h3><p><b>9,90 € / mois</b> <i>(0 € Bêta)</i></p><p style='font-size:0.84rem;'>Favoris cloud • Audio • Export</p></div>", unsafe_allow_html=True)
        if st.button("Activer Pro", type="primary", key="p_pr", use_container_width=True):
            st.session_state.plan_beta = "Expat Pro (Bêta)"
            notifier("Expat Pro Bêta activé")
            st.rerun()
    with col_t:
        st.markdown("<div class='plan-team'><h3>Team</h3><p><b>29 € / mois</b> <i>(0 € Bêta)</i></p><p style='font-size:0.84rem;'>Tout Pro • Multi-accès • Guides</p></div>", unsafe_allow_html=True)
        if st.button("Activer Team", key="p_tm", use_container_width=True):
            st.session_state.plan_beta = "Team (Bêta)"
            notifier("Team Bêta activé")
            st.rerun()

elif vue == "⚙️ Settings":
    st.title("⚙️ Settings")
    t_auth, t_mfa, t_rgpd = st.tabs(["Connexion / Compte", "MFA (2FA)", "RGPD & Données"])

    with t_auth:
        if st.session_state.user:
            st.success(f"Connecté : **{st.session_state.user.email}**")
            if st.button("🚪 Déconnexion", key="btn_logout", use_container_width=True):
                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass
                st.session_state.user = None
                st.session_state.mfa_factors = []
                st.rerun()
        else:
            st.caption("Si la confirmation par mail est active dans Supabase, valide le lien reçu avant de te connecter.")
            sub_in, sub_up, sub_ml = st.tabs(["Se connecter", "Créer un compte", "Lien mail"])
            with sub_in:
                with st.form("form_login"):
                    em = st.text_input("Email")
                    pw = st.text_input("Mot de passe", type="password")
                    if st.form_submit_button("Connexion", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_in_with_password({"email": em.strip(), "password": pw})
                            if r.user:
                                st.session_state.user = r.user
                                rafraichir_mfa()
                                notifier("Connecté !")
                                st.rerun()
                        except Exception as e:
                            st.error(f"Connexion impossible : {e}")
            with sub_up:
                with st.form("form_signup"):
                    em2 = st.text_input("Email")
                    pw2 = st.text_input("Mot de passe (8 car. min conseillé)", type="password")
                    if st.form_submit_button("Créer le compte", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_up({"email": em2.strip(), "password": pw2})
                            if r.user:
                                st.success("Compte créé. Si un mail de confirmation a été envoyé, valide-le puis connecte-toi dans 'Se connecter'.")
                        except Exception as e:
                            st.error(f"Erreur inscription : {e}")
            with sub_ml:
                with st.form("form_magic"):
                    em3 = st.text_input("Email")
                    if st.form_submit_button("Envoyer un lien de connexion", type="primary", use_container_width=True):
                        try:
                            supabase.auth.sign_in_with_otp({"email": em3.strip()})
                            st.success("Lien envoyé par email.")
                        except Exception as e:
                            st.error(f"Erreur envoi mail : {e}")

    with t_mfa:
        if not st.session_state.user:
            st.info("Connecte-toi d'abord pour gérer la double authentification (MFA TOTP).")
        else:
            rafraichir_mfa()
            st.caption(f"Facteurs TOTP enregistrés : **{len(st.session_state.mfa_factors)}**")
            for f_idx, f_item in enumerate(st.session_state.mfa_factors):
                fid = getattr(f_item, "id", None) or (f_item.get("id") if isinstance(f_item, dict) else "")
                fstatus = getattr(f_item, "status", None) or (f_item.get("status") if isinstance(f_item, dict) else "actif")
                with st.container(border=True):
                    st.write(f"Facteur TOTP (`{fid[:8] if fid else 'id'}`) • Statut : **{fstatus}**")
                    if fid and st.button("Retirer ce facteur MFA", key=f"mfa_unenroll_{f_idx}"):
                        try:
                            supabase.auth.mfa.unenroll({"factor_id": fid})
                            rafraichir_mfa()
                            notifier("Facteur MFA retiré.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Erreur retrait MFA : {e}")
            if st.button("Activer / Générer un secret TOTP", type="primary", key="mfa_enroll"):
                try:
                    enr = supabase.auth.mfa.enroll({"factor_type": "totp", "friendly_name": "WorkAbroad"})
                    st.session_state.mfa_enroll_data = enr
                    st.rerun()
                except Exception as e:
                    st.error(f"MFA non activé côté Supabase : {e}")
            if st.session_state.get("mfa_enroll_data"):
                totp_info = getattr(st.session_state.mfa_enroll_data, "totp", None)
                secret_val = getattr(totp_info, "secret", "") if totp_info else ""
                factor_id = getattr(st.session_state.mfa_enroll_data, "id", "")
                if secret_val:
                    st.code(secret_val, language="text")
                code_6 = st.text_input("Code à 6 chiffres de ton appli d'authentification :", key="mfa_code_input")
                if st.button("Vérifier le code MFA", key="mfa_verify_btn") and factor_id and code_6:
                    try:
                        ch = supabase.auth.mfa.challenge({"factor_id": factor_id})
                        supabase.auth.mfa.verify({"factor_id": factor_id, "challenge_id": ch.id, "code": code_6.strip()})
                        st.session_state.pop("mfa_enroll_data", None)
                        rafraichir_mfa()
                        notifier("MFA activé !")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Code invalide : {e}")

    with t_rgpd:
        st.markdown("### Protection des données (RGPD)")
        st.write("• **Aucune IA tierce :** tes textes ne sont pas envoyés à un modèle d'IA externe.")
        st.write("• **Données collectées :** uniquement ton email (si connecté) et tes favoris enregistrés.")
        st.write("• **Droits d'accès et de suppression :** tu peux exporter tes favoris ou effacer tes données enregistrées à tout moment.")
        if favoris:
            export_rgpd = "\n\n---\n\n".join([f"### {f['categorie']}\n{f['contenu']}" for f in favoris])
            st.download_button("⬇️ Exporter mes données (.txt)", export_rgpd.encode("utf-8"), "workabroad_rgpd_export.txt", "text/plain", key="rgpd_export_btn", use_container_width=True)
        if st.button("🗑️ Supprimer tous mes favoris enregistrés", key="rgpd_delete_all"):
            if st.session_state.user:
                try:
                    supabase.table("carnet").delete().eq("user_id", st.session_state.user.id).execute()
                except Exception:
                    pass
            st.session_state.favoris_local = []
            notifier("Données favoris supprimées.")
            st.rerun()

# --- BARRE DE NAVIGATION FIXÉE EN BAS (MOBILE & PC) ---
d1, d2, d3, d4, d5 = st.columns(5)
if d1.button("🏠", key="dock_home", use_container_width=True, help="Accueil"):
    st.session_state.mode_vue = "🏠 Accueil"
    st.rerun()
if d2.button("📚", key="dock_phrases", use_container_width=True, help="Phrases"):
    st.session_state.mode_vue = "📚 Phrases"
    st.rerun()
if d3.button("🔎", key="dock_dec", use_container_width=True, help="Décodeur"):
    st.session_state.mode_vue = "🔎 Décodeur"
    st.rerun()
if d4.button("💎", key="dock_plans", use_container_width=True, help="Plans"):
    st.session_state.mode_vue = "💎 Plans"
    st.rerun()
if d5.button("⚙️", key="dock_settings", use_container_width=True, help="Settings / Connexion / MFA / RGPD"):
    st.session_state.mode_vue = "⚙️ Settings"
    st.rerun()
