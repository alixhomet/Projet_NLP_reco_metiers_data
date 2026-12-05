"""Recueille une expérience et lance l’analyse du profil."""

import ui  # noqa: F401  (doit rester le premier import pour configurer sys.path)
import streamlit as st

from src import recommend, storage

st.set_page_config(
    page_title="Votre expérience | Reco métiers",
    page_icon="📝",
    layout="centered",
    initial_sidebar_state="collapsed",
)

CLE_RECIT = "open.q_projet"

NIVEAUX = {
    "jamais_fait": "Je n’ai jamais fait cette activité",
    "ne_connait_pas": "Je ne connais pas assez cette activité pour me situer",
    1: "J’ai commencé à découvrir cette activité",
    2: "Je la réalise avec un accompagnement régulier",
    3: "Je la réalise avec un peu d’aide",
    4: "Je la réalise en autonomie",
    5: "Je la réalise en autonomie et je peux guider quelqu’un",
}

ACTIVITES = {
    "stats": (
        "Comparer des chiffres",
        "Repérer ce qui change et expliquer ce que cela signifie.",
    ),
    "ml": (
        "Utiliser un outil d’IA",
        "Tester un outil sur plusieurs exemples et vérifier ses réponses.",
    ),
    "ingenierie_donnees": (
        "Organiser des informations",
        "Réunir des informations de plusieurs sources pour les retrouver facilement.",
    ),
    "bi": (
        "Créer un tableau de suivi",
        "Choisir des indicateurs qui aident une équipe à prendre une décision.",
    ),
    "gouvernance": (
        "Protéger des informations personnelles",
        "Choisir quelles informations conserver et qui peut y accéder.",
    ),
    "gestion_projet": (
        "Coordonner un projet",
        "Répartir le travail, suivre l’avancement et faire le point avec l’équipe.",
    ),
}

TITRES_SECTIONS = {
    "open": "D’autres expériences",
    "likert": "Ce que vous savez faire",
    "guided": "Des situations que vous avez rencontrées",
    "tools": "Vos outils",
    "profile": "Votre parcours",
    "preferences": "Ce que vous aimeriez faire",
}

st.markdown(
    """
    <style>
        .stApp {
            background: #f8f7f3;
        }

        .st-key-questionnaire_page h1 {
            color: #132d29;
            font-size: clamp(2.15rem, 5vw, 3.35rem);
            letter-spacing: -0.045em;
            line-height: 1.08;
        }

        .st-key-questionnaire_page h2,
        .st-key-questionnaire_page h3 {
            color: #132d29;
        }

        .st-key-questionnaire_recit {
            background: #fff;
            border: 1px solid #d5dfd9;
            border-radius: 1rem;
            padding: clamp(1rem, 3vw, 1.4rem);
        }

        .questionnaire-exemple {
            background: #e8f1eb;
            border-left: 3px solid #649a84;
            border-radius: 0.5rem;
            color: #263f36;
            line-height: 1.55;
            margin: 0;
            padding: 0.85rem 1rem;
        }

        .questionnaire-exemple strong {
            display: block;
            margin-bottom: 0.2rem;
        }

        .st-key-questionnaire_envoi button {
            background: #176354;
            border: 1px solid #176354;
            border-radius: 0.65rem;
            color: #fff;
            min-height: 2.85rem;
            padding: 0.6rem 1.1rem;
        }

        .st-key-questionnaire_envoi button:hover {
            background: #104c40;
            border-color: #104c40;
            color: #fff;
        }

        .st-key-questionnaire_envoi button:focus-visible {
            outline: 3px solid #176354;
            outline-offset: 3px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def afficher_question(section_id: str, question: dict) -> None:
    """Affiche un champ en conservant la clé attendue par le stockage."""
    question_id = question["id"]
    key = f"{section_id}.{question_id}"
    type_question = question["type"]
    texte = question["text"]

    if type_question == "single":
        st.selectbox(
            texte,
            options=question["options"],
            index=None,
            placeholder="Choisir une réponse",
            key=key,
        )
    elif type_question == "number":
        st.number_input(
            texte,
            min_value=question["min"],
            max_value=question["max"],
            value=None,
            step=1,
            key=key,
        )
    elif type_question == "likert":
        titre, description = ACTIVITES.get(question_id, (texte, ""))
        st.markdown(f"**{titre}**")
        if description:
            st.caption(description)

        st.selectbox(
            f"Votre expérience · {titre}",
            options=list(NIVEAUX),
            format_func=NIVEAUX.__getitem__,
            index=None,
            placeholder="Choisir ce qui vous correspond",
            label_visibility="collapsed",
            key=key,
        )
    elif type_question == "multi":
        st.multiselect(
            texte,
            options=question["options"],
            placeholder="Sélectionner vos réponses",
            key=key,
        )
    elif type_question == "open":
        st.text_area(texte, height=100, key=key)
    elif type_question == "yes_no_detail":
        reponse = st.radio(
            texte,
            options=["oui", "non"],
            format_func=str.capitalize,
            index=None,
            horizontal=True,
            key=key,
        )
        if reponse == "oui":
            st.text_area(question["detail_label"], height=100, key=f"{key}.detail")


def collecter_reponses(questionnaire: dict) -> dict:
    """Prépare les réponses attendues par storage.build_answers."""
    valeurs = {}

    for section in questionnaire["sections"]:
        for question in section["questions"]:
            key = f"{section['id']}.{question['id']}"
            valeur = st.session_state.get(key)

            if isinstance(valeur, str):
                valeur = valeur.strip()

            if valeur in (None, "", []):
                continue

            if question["type"] == "likert" and valeur in (
                "jamais_fait",
                "ne_connait_pas",
            ):
                continue

            valeurs[key] = valeur

            if question["type"] == "yes_no_detail" and valeur == "oui":
                detail_key = f"{key}.detail"
                detail = (st.session_state.get(detail_key) or "").strip()
                if detail:
                    valeurs[detail_key] = detail

    return valeurs


questionnaire = ui.get_questionnaire()
sections = {section["id"]: section for section in questionnaire["sections"]}
ordre_sections = [
    *TITRES_SECTIONS,
    *(section_id for section_id in sections if section_id not in TITRES_SECTIONS),
]

with st.container(key="questionnaire_page"):
    st.title("Racontez votre expérience")
    st.write(
        "Décrivez une activité que vous avez réalisée au travail, en formation, "
        "dans une association ou dans un projet personnel. L’application "
        "rapproche votre récit des compétences du référentiel pour vous "
        "expliquer quelles pistes de métiers de la donnée explorer."
    )

    with st.container(key="questionnaire_recit"):
        st.text_area(
            "Votre récit",
            height=155,
            placeholder=(
                "Quelle était la situation ? Qu’avez-vous fait vous-même ? "
                "Qu’avez-vous obtenu ou constaté ?"
            ),
            key=CLE_RECIT,
        )
        st.caption("Évitez les noms, coordonnées et informations confidentielles.")

        st.markdown(
            """
            <p class="questionnaire-exemple">
                <strong>Un exemple en magasin</strong>
                J’ai créé un tableau pour suivre les ruptures de stock
                et présenté un bilan chaque semaine à l’équipe.
            </p>
            """,
            unsafe_allow_html=True,
        )

    with st.expander("Compléter mon profil · facultatif"):
        st.caption(
            "Ajoutez les réponses qui décrivent votre parcours. "
            "Vous pouvez laisser les autres questions vides."
        )

        for section_id in ordre_sections:
            section = sections.get(section_id)
            if section is None:
                continue

            questions = [
                question
                for question in section["questions"]
                if f"{section_id}.{question['id']}" != CLE_RECIT
            ]
            if not questions:
                continue

            st.subheader(TITRES_SECTIONS.get(section_id, section["title"]))
            if section_id == "likert":
                st.caption(
                    "Pour chaque activité, choisissez ce qui décrit "
                    "le mieux votre expérience."
                )
            elif section_id == "guided":
                st.caption("Pour chaque « Oui », décrivez brièvement votre rôle.")

            for question in questions:
                afficher_question(section_id, question)

    with st.container(key="questionnaire_envoi"):
        st.caption(
    "Évitez les noms, coordonnées et informations confidentielles. "
    "Pour lancer l’analyse, vos réponses sont enregistrées dans un fichier "
    "sur la machine qui héberge l’application."
)

        if st.button("Découvrir mes pistes de métiers", type="primary"):
            valeurs = collecter_reponses(questionnaire)

            if not valeurs.get(CLE_RECIT):
                st.warning("Ajoutez quelques phrases dans « Votre récit ».")
            else:
                with st.spinner("Analyse de votre expérience…"):
                    answers = storage.build_answers(questionnaire, valeurs)
                    results = recommend.run_engine(answers, ui.get_reference())
                    storage.save_session(answers)

                st.session_state["answers"] = answers
                st.session_state["results"] = results
                st.switch_page("pages/2_Resultats.py")