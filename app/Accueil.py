"""Présente Reco métiers et donne accès au questionnaire."""

import ui  # noqa: F401  (doit rester le premier import pour configurer sys.path)
from base64 import b64encode
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Reco métiers",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PHOTO = Path(__file__).resolve().parent / "assets" / "accueil.png"

referentiel = ui.get_reference()
nombre_metiers = len(referentiel["jobs"])
nombre_competences = len(referentiel["competencies"])
nombre_blocs = len(referentiel["blocks"])

st.markdown(
    """
    <style>
        .stApp {
            background: #f8f7f3;
        }

        .accueil-marque {
            color: #176354;
            font-size: 0.9rem;
            font-weight: 750;
            letter-spacing: 0.035em;
            margin: 0 0 1.1rem;
        }

        h1.accueil-titre {
            color: #132d29;
            font-size: clamp(2.35rem, 4vw, 4rem);
            font-weight: 780;
            letter-spacing: -0.05em;
            line-height: 1.05;
            margin: 0;
            padding: 0;
            text-wrap: balance;
        }

        .accueil-intro {
            color: #425854;
            font-size: 1.13rem;
            line-height: 1.65;
            max-width: 33rem;
            margin: 1.15rem 0 0;
        }

        .st-key-accueil_actions button {
            background: #176354;
            border: 1px solid #176354;
            border-radius: 0.65rem;
            color: #fff;
            min-height: 2.9rem;
            padding: 0.65rem 1.15rem;
        }

        .st-key-accueil_actions button:hover {
            background: #104c40;
            border-color: #104c40;
            color: #fff;
        }

        .st-key-accueil_actions button:focus-visible {
            outline: 3px solid #176354;
            outline-offset: 3px;
        }

        .accueil-carte {
            background: #143b34;
            border: 1px solid #143b34;
            border-radius: 1.2rem;
            color: #fff;
            overflow: hidden;
        }

        .accueil-carte img {
            display: block;
            width: 100%;
            height: auto;
        }

        .accueil-carte-contenu {
            padding: clamp(1.2rem, 2.5vw, 2rem);
        }

        .accueil-carte h2 {
            color: #fff;
            font-size: 1.15rem;
            margin: 0 0 0.8rem;
            padding: 0;
        }

        .accueil-carte blockquote {
            border-left: 2px solid #8bc7ad;
            color: #fff;
            font-size: 1.03rem;
            line-height: 1.55;
            margin: 0 0 1rem;
            padding: 0 0 0 0.85rem;
        }

        .accueil-carte p {
            color: #d7eae2;
            line-height: 1.5;
            margin: 0;
        }

        .accueil-carte strong {
            color: #fff;
        }

        .accueil-methode {
            border-top: 1px solid #d5dfd9;
            margin-top: 1.5rem;
            padding-top: 1.45rem;
        }

        .accueil-methode h2 {
            color: #132d29;
            font-size: 1.5rem;
            letter-spacing: -0.025em;
            margin: 0 0 0.85rem;
            padding: 0;
        }

        .accueil-etapes {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
            gap: 1rem 2rem;
            list-style: none;
            margin: 0;
            padding: 0;
        }

        .accueil-etapes li {
            color: #425854;
            line-height: 1.55;
        }

        .accueil-etapes strong {
            color: #176354;
            display: block;
            margin-bottom: 0.2rem;
        }

        @media (max-width: 640px) {
            h1.accueil-titre {
                font-size: 2.25rem;
            }

            .accueil-intro {
                font-size: 1.04rem;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

presentation, illustration = st.columns(
    [1.05, 1],
    gap="large",
    vertical_alignment="center",
)

with presentation:
    st.markdown(
        f"""
        <p class="accueil-marque">Reco métiers</p>
        <h1 class="accueil-titre">
            Explorez les métiers de la donnée à partir de votre expérience
        </h1>
        <p class="accueil-intro">
            Décrivez une activité que vous avez réalisée. Votre récit aide à
            repérer vos compétences et à vous proposer jusqu’à trois pistes
            parmi {nombre_metiers} métiers de la donnée, avec une explication
            pour chacune.
        </p>
        """,
        unsafe_allow_html=True,
    )

    with st.container(key="accueil_actions"):
        if st.button("Décrire mon expérience", type="primary"):
            st.switch_page("pages/1_Questionnaire.py")

        st.page_link(
            "pages/4_Referentiel.py",
            label=f"Voir les {nombre_metiers} métiers du référentiel",
        )

with illustration:
    image_html = ""
    if PHOTO.is_file():
        photo_base64 = b64encode(PHOTO.read_bytes()).decode("ascii")
        image_html = f'<img src="data:image/png;base64,{photo_base64}" alt="">'

    st.markdown(
        f"""
        <section class="accueil-carte" aria-labelledby="accueil-titre-exemple">
            {image_html}
            <div class="accueil-carte-contenu">
                <h2 id="accueil-titre-exemple">Un exemple en magasin</h2>
                <blockquote>
                    J’ai créé un tableau pour suivre les ruptures de stock
                    et présenté un bilan chaque semaine à l’équipe.
                </blockquote>
                <p>
                    Ce récit peut illustrer deux compétences du référentiel,
                    <strong>Tableaux de bord</strong> et
                    <strong>Présentation de résultats</strong>.
                </p>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

ui.fake_banner()

st.markdown(
    f"""
    <section class="accueil-methode" aria-labelledby="accueil-titre-methode">
        <h2 id="accueil-titre-methode">Comment une piste est proposée</h2>
        <ol class="accueil-etapes">
            <li>
                <strong>Vous racontez une expérience.</strong>
                Elle peut venir d’un emploi, d’une formation, d’une association
                ou d’un projet personnel.
            </li>
            <li>
                <strong>Le modèle compare le sens des textes.</strong>
                Il rapproche des passages de votre récit des descriptions
                des compétences du référentiel.
            </li>
            <li>
                <strong>Le moteur classe les métiers.</strong>
                Il tient compte des compétences repérées et de leur importance
                pour chaque métier.
            </li>
        </ol>
    </section>
    """,
    unsafe_allow_html=True,
)

with st.expander("Voir la méthode de calcul"):
    st.write(
        "Le traitement automatique du langage (NLP) représente les passages "
        "du récit et les descriptions de compétences par des vecteurs. "
        "La similarité cosinus mesure leur proximité. Le moteur utilise "
        "ensuite les rapprochements pour calculer la couverture des compétences "
        "de chaque métier et la combiner avec l’affinité du profil."
    )
    st.caption(
        "Après l’analyse, la page Transparence permet de consulter la carte "
        "de similarité et le détail du calcul."
    )

st.caption(
    f"Référentiel construit à partir du ROME de France Travail · "
    f"{nombre_metiers} métiers · {nombre_competences} compétences · "
    f"{nombre_blocs} blocs"
)