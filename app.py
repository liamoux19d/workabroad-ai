import io
import streamlit as st
from gtts import gTTS
from supabase import create_client, Client

st.set_page_config(page_title="WorkAbroad", page_icon="🌍", layout="centered", initial_sidebar_state="expanded")

defaults = {
    "theme": "dark", "user": None, "favoris_local": [], "quiz_idx": 0, "quiz_score": 0,
    "pays": "États-Unis 🇺🇸", "mode_vue": "📚 Phrases", "plan_beta": "Starter",
    "notif_toast": True, "notif_email_login": True
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

if st.session_state.theme == "light":
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background-color: #FFFFFF !important; color: #0F172A !important;}
    [data-testid="stSidebar"] {background-color: #F8FAFC !important; border-right: 1px solid #E2E8F0 !important;}
    .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3 {color: #0F172A !important;}
    [data-testid="stVerticalBlockBorderWrapper"] {background-color: #F8FAFC !important; border: 1px solid #E2E8F0 !important; border-radius: 14px !important;}
    input, textarea, select, [data-baseweb="select"] > div {background-color: #FFFFFF !important; color: #0F172A !important; border-color: #CBD5E1 !important; border-radius: 12px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 14px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
    </style>""", unsafe_allow_html=True)
else:
    st.markdown("""<style>
    #MainMenu, [data-testid="stToolbarActions"], footer {visibility: hidden;}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background-color: #0D1117 !important; color: #F1F5F9 !important;}
    [data-testid="stSidebar"] {background-color: #161B22 !important; border-right: 1px solid #21262D !important;}
    [data-testid="stVerticalBlockBorderWrapper"] {background-color: #161B22 !important; border-color: #30363D !important; border-radius: 14px !important;}
    input, textarea, select, [data-baseweb="select"] > div {background-color: #161B22 !important; color: #F1F5F9 !important; border-color: #30363D !important; border-radius: 12px !important;}
    button[kind="primary"] {background-color: #2563EB !important; border: none !important; border-radius: 14px !important;}
    button[kind="primary"] p, button[kind="primary"] span {color: #FFFFFF !important;}
    </style>""", unsafe_allow_html=True)

st.markdown("""<style>
.plan-card-starter {border: 1.5px solid #10B981 !important; border-radius: 16px; padding: 16px; background: linear-gradient(160deg, rgba(16,185,129,0.12), rgba(15,23,42,0.02));}
.plan-card-pro {border: 1.5px solid #3B82F6 !important; border-radius: 16px; padding: 16px; background: linear-gradient(160deg, rgba(59,130,246,0.18), rgba(99,102,241,0.08)); box-shadow: 0 0 24px rgba(59,130,246,0.14);}
.plan-card-team {border: 1.5px solid #A855F7 !important; border-radius: 16px; padding: 16px; background: linear-gradient(160deg, rgba(168,85,247,0.16), rgba(236,72,153,0.06));}
.plan-badge-s {display:inline-block; padding:2px 8px; border-radius:999px; font-size:0.75rem; font-weight:700; background:rgba(16,185,129,0.18); color:#10B981 !important;}
.plan-badge-p {display:inline-block; padding:2px 8px; border-radius:999px; font-size:0.75rem; font-weight:700; background:rgba(59,130,246,0.22); color:#60A5FA !important;}
.plan-badge-t {display:inline-block; padding:2px 8px; border-radius:999px; font-size:0.75rem; font-weight:700; background:rgba(168,85,247,0.22); color:#C084FC !important;}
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
    "Relancer un mail sans réponse": [
        {"pays": "États-Unis 🇺🇸", "ton": "Direct", "en": "Bumping this to the top of your inbox in case it got buried. Any thoughts?", "fr": "Je remonte ce mail en haut de ta boîte au cas où il se serait perdu. T'en penses quoi ?", "code": "Très courant et jamais perçu comme agressif aux US."},
        {"pays": "Royaume-Uni 🇬🇧", "ton": "Diplomate", "en": "Just checking in gently on my previous email whenever you have a moment.", "fr": "Je prends juste des nouvelles de mon mail précédent quand tu auras un moment.", "code": "Poli, patient, zéro pression directe."},
        {"pays": "Nouvelle-Zélande 🇳🇿", "ton": "Décontracté", "en": "Hey, just circling back on this one whenever you get a spare minute!", "fr": "Salut, je reviens juste là-dessus quand tu auras une minute !", "code": "Très décontracté et bienveillant."},
    ],
}

DECODEUR = {
    "circle back": ("Revenir sur un sujet plus tard.", "Let's circle back on this tomorrow morning."),
    "bandwidth": ("Temps ou capacité disponible pour prendre une tâche.", "I don't have the bandwidth for this right now."),
    "eod": ("End Of Day : avant la fin de la journée de travail.", "I'll send the file over by EOD."),
    "touch base": ("Faire un point rapide (oral ou écrit).", "Let's touch base on Friday to check progress."),
    "loop in": ("Ajouter quelqu'un dans la boucle (email ou réunion).", "I'll loop Sarah in so she's aware."),
    "take this offline": ("En discuter à part après la réunion.", "Good point—let's take this offline after the call."),
    "heads up": ("Alerte rapide / prévenir à l'avance.", "Just a quick heads up, the meeting moved to 3 PM."),
    "arvo": ("Après-midi (argot pro courant en Australie / Nouvelle-Zélande).", "I'll send it through this arvo."),
    "sweet as": ("Parfait / pas de souci (Nouvelle-Zélande / Australie).", "Sweet as, thanks for sorting that out!"),
}
favoris = lire_favoris()

with st.sidebar:
    st.markdown("## 🌍 WorkAbroad")
    st.caption("Guide de poche anglais pro • `BÊTA`")
    st.divider()

    nav_items = [
        ("📚 Phrases", "nav_phrases"),
        ("🔎 Décodeur", "nav_decodeur"),
        ("🎯 Quiz", "nav_quiz"),
        (f"⭐ Favoris ({len(favoris)})", "nav_favs"),
        ("💎 Plans", "nav_plans"),
        ("⚙️ Settings", "nav_settings"),
    ]
    for label_n, key_n in nav_items:
        if st.button(label_n, key=key_n, use_container_width=True):
            st.session_state.mode_vue = label_n.split(" (")[0]
            st.rerun()

    st.divider()
    st.session_state.pays = st.selectbox("Pays / Accent :", list(ACCENTS.keys()), index=list(ACCENTS.keys()).index(st.session_state.pays), key="side_pays")
    if st.session_state.user:
        st.caption(f"🟢 Connecté : **{st.session_state.user.email}**")
    else:
        st.caption("⚪ Mode invité (Favoris locaux)")
    st.caption(f"Plan actif : **{st.session_state.plan_beta}**")

vue = st.session_state.mode_vue
pays = st.session_state.pays

if vue == "📚 Phrases":
    st.title("📚 Phrases prêtes à copier")
    st.caption("Choisis une situation et récupère la formulation adaptée au pays.")
    sit_choisie = st.selectbox("Situation :", list(SITUATIONS.keys()), key="sit_sel")
    afficher_tous = st.toggle("Afficher tous les pays", value=True, key="show_all_countries")

    items = SITUATIONS[sit_choisie]
    if not afficher_tous:
        items = [x for x in items if x["pays"] == pays]

    if not items:
        st.info(f"Aucune fiche spécifique pour **{pays}** dans cette situation — active **Afficher tous les pays**.")
    for idx, item in enumerate(items):
        with st.container(border=True):
            st.markdown(f"**{item['pays']}** • *{item['ton']}*")
            st.markdown(f"#### \"{item['en']}\"")
            st.write(f"🇫🇷 {item['fr']}")
            st.info(f"💡 **Code culturel :** {item['code']}")
            b1, b2 = st.columns([1.2, 1.5])
            if b1.button("🔊 Écouter", key=f"aud_{sit_choisie}_{idx}"):
                aud = generer_audio(item["en"], item["pays"])
                if aud:
                    st.audio(aud, format="audio/mp3")
            if b2.button("⭐ Sauver", key=f"fav_{sit_choisie}_{idx}"):
                sauver_favori(f"{item['pays']} • {sit_choisie}", f"\"{item['en']}\"\n\n🇫🇷 {item['fr']}\n\n💡 {item['code']}")
                notifier("Ajouté aux favoris !")
                st.rerun()

elif vue == "🔎 Décodeur":
    st.title("🔎 Décodeur d'expressions pro")
    st.caption("Tape un mot entendu en réunion ou vu sur Slack/Teams.")
    req = st.text_input("Expression à chercher :", placeholder="Ex: bandwidth, circle back, EOD, arvo...", key="dec_input")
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
elif vue == "🎯 Quiz":
    st.title("🎯 Quiz Express")
    st.caption("Teste tes réflexes d'anglais pro en 30 secondes.")
    questions = [
        ("Que signifie « I don't have the bandwidth » ?", ["Je n'ai pas assez de temps/capacité", "Mon Wi-Fi est lent", "Je suis en congé"], "Je n'ai pas assez de temps/capacité"),
        ("Que signifie « Let's take this offline » ?", ["Couper internet", "En discuter à part après la réunion", "Annuler le projet"], "En discuter à part après la réunion"),
        ("Au UK, que veut dire « It might be a bit tight » ?", ["C'est trop cher", "C'est quasiment impossible dans ce délai", "C'est validé"], "C'est quasiment impossible dans ce délai"),
        ("En Nouvelle-Zélande, que veut dire « Sweet as » ?", ["Très sucré", "Parfait / pas de souci", "Trop cher"], "Parfait / pas de souci"),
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
                    notifier("✅ Bonne réponse !")
                else:
                    notifier(f"❌ Attendu : {bonne}")
                st.session_state.quiz_idx += 1
                st.rerun()
    else:
        st.success(f"Terminé ! Ton score : **{st.session_state.quiz_score} / {len(questions)}**")
        if st.button("🔄 Recommencer", type="primary", key="q_reset"):
            st.session_state.quiz_idx = 0
            st.session_state.quiz_score = 0
            st.rerun()

elif vue == "⭐ Favoris":
    st.title("⭐ Mes Favoris")
    if not favoris:
        st.info("Tu n'as encore aucune phrase en favori. Ajoutes-en depuis **📚 Phrases** !")
    else:
        export = "\n\n---\n\n".join([f"### {f['categorie']}\n{f['contenu']}" for f in favoris])
        st.download_button("⬇️ Télécharger mes favoris (.txt)", export.encode("utf-8"), "workabroad_favoris.txt", "text/plain", type="primary", use_container_width=True)
        for i, fav in enumerate(favoris):
            with st.container(border=True):
                st.markdown(f"**{fav['categorie']}**")
                st.markdown(fav["contenu"])
                if st.button("🗑️ Retirer", key=f"rem_fav_{i}"):
                    supprimer_favori(fav)
                    st.rerun()

elif vue == "💎 Plans":
    st.title("💎 WorkAbroad Bêta & Plans")
    st.caption(f"Plan actuel : **{st.session_state.plan_beta}** • En phase Bêta, les offres payantes sont testables gratuitement.")

    col_f, col_p, col_t = st.columns(3)
    with col_f:
        st.markdown("<div class='plan-card-starter'><span class='plan-badge-s'>DÉCOUVERTE</span><h3>🆓 Starter</h3><p><b>0 € / mois</b></p><p style='font-size:0.85rem; opacity:0.85;'>• Phrases & Décodeur<br>• Favoris locaux<br>• 6 pays inclus</p></div>", unsafe_allow_html=True)
        if st.button("Choisir Starter", key="plan_starter", use_container_width=True):
            st.session_state.plan_beta = "Starter"
            notifier("Plan Starter activé")
            st.rerun()

    with col_p:
        st.markdown("<div class='plan-card-pro'><span class='plan-badge-p'>POPULAIRE BÊTA</span><h3>🚀 Expat Pro</h3><p><b>9,90 € / mois</b> <i>(0 € Bêta)</i></p><p style='font-size:0.85rem; opacity:0.85;'>• Favoris synchronisés cloud<br>• Audio illimité 6 accents<br>• Export fiche mémo (.txt)</p></div>", unsafe_allow_html=True)
        if st.button("Activer Pro Bêta", type="primary", key="plan_pro", use_container_width=True):
            st.session_state.plan_beta = "Expat Pro (Bêta)"
            notifier("Offre Expat Pro Bêta activée !")
            st.rerun()

    with col_t:
        st.markdown("<div class='plan-card-team'><span class='plan-badge-t'>ÉQUIPE</span><h3>💼 Team</h3><p><b>29 € / mois</b> <i>(0 € Bêta)</i></p><p style='font-size:0.85rem; opacity:0.85;'>• Tout Expat Pro<br>• Accès multi-utilisateurs<br>• Guides pays sur-mesure</p></div>", unsafe_allow_html=True)
        if st.button("Activer Team Bêta", key="plan_team", use_container_width=True):
            st.session_state.plan_beta = "Team (Bêta)"
            notifier("Offre Team Bêta activée !")
            st.rerun()

elif vue == "⚙️ Settings":
    st.title("⚙️ Settings")
    s_acc, s_gen, s_not, s_rgpd = st.tabs(["Compte & Connexion", "Général", "Notifications", "Confidentialité"])

    with s_acc:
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
            st.caption("Connecte-toi pour sauvegarder tes favoris dans la base de données Supabase.")
            t_magic, t_in, t_up = st.tabs(["Lien par email", "Mot de passe", "Créer un compte"])
            with t_magic:
                with st.form("magic_login"):
                    em_m = st.text_input("Ton email")
                    if st.form_submit_button("📩 Envoyer un lien de connexion par mail", type="primary", use_container_width=True):
                        try:
                            supabase.auth.sign_in_with_otp({"email": em_m.strip()})
                            st.success("Mail de connexion envoyé ! Vérifie ta boîte de réception (et les spams).")
                        except Exception as e:
                            st.error(f"Impossible d'envoyer le mail : {e}")
            with t_in:
                with st.form("pw_login"):
                    em = st.text_input("Email")
                    pw = st.text_input("Mot de passe", type="password")
                    if st.form_submit_button("Se connecter", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_in_with_password({"email": em.strip(), "password": pw})
                            if r.user:
                                st.session_state.user = r.user
                                notifier("Connexion réussie !")
                                st.rerun()
                        except Exception:
                            st.error("Identifiants incorrects.")
            with t_up:
                with st.form("pw_signup"):
                    em2 = st.text_input("Email")
                    pw2 = st.text_input("Mot de passe (6 car. min)", type="password")
                    if st.form_submit_button("Créer mon compte", type="primary", use_container_width=True):
                        try:
                            r = supabase.auth.sign_up({"email": em2.strip(), "password": pw2})
                            if r.user:
                                st.session_state.user = r.user
                                st.success("Compte créé ! Vérifie tes emails si une confirmation est demandée.")
                                st.rerun()
                        except Exception as e:
                            st.error(f"Erreur : {e}")

    with s_gen:
        clair = st.toggle("☀️ Mode Clair (désactivé = Mode Sombre)", value=(st.session_state.theme == "light"), key="set_theme")
        if ("light" if clair else "dark") != st.session_state.theme:
            st.session_state.theme = "light" if clair else "dark"
            st.rerun()
        st.session_state.pays = st.selectbox("Pays / Accent par défaut", list(ACCENTS.keys()), index=list(ACCENTS.keys()).index(st.session_state.pays), key="set_pays")

    with s_not:
        st.session_state.notif_toast = st.toggle("Notifications rapides dans l'app (toast)", value=st.session_state.notif_toast, key="set_notif_toast")
        st.session_state.notif_email_login = st.toggle("Recevoir un email lors de la connexion (Magic Link)", value=st.session_state.notif_email_login, key="set_notif_mail")
        st.caption("Les emails de connexion et de confirmation sont envoyés directement par Supabase Auth.")

    with s_rgpd:
        st.markdown("**Protection de tes données (RGPD)**")
        st.caption("• Aucune IA externe ne reçoit tes données.\n• Seuls ton email (si tu crées un compte) et tes favoris sont stockés dans Supabase.\n• Tu peux exporter ou supprimer tes favoris à tout moment depuis l'onglet **Favoris**.")
