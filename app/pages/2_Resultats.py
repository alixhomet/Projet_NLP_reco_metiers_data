"""Affiche les pistes de métiers, les scores par famille et l’export JSON."""

import ui  # noqa: F401  (doit rester le premier import pour configurer sys.path)
import json
from html import escape

import streamlit as st

from src import viz

st.set_page_config(
    page_title="Vos pistes de métiers | Reco métiers",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .stApp { background: #f8f7f3; }

        .st-key-resultats_page h1 {
            color: #132d29;
            font-size: clamp(2.1rem, 3.5vw, 3.15rem);
            letter-spacing: -0.045em;
        }

        .pistes-grille, .blocs-grille {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
            gap: 1rem;
        }

        .piste {
            display: grid;
            grid-template-rows: subgrid;
            grid-row: span 5;
            gap: 0.7rem;
            min-width: 0;
            padding: 1.15rem;
            background: #fff;
            border: 1px solid #d5dfd9;
            border-radius: 1rem;
            color: #132d29;
            overflow-wrap: anywhere;
        }

        .piste h2 {
            color: inherit;
            font-size: 1.25rem;
            line-height: 1.25;
            margin: 0;
            padding: 0;
        }

        .piste .piste-score {
            color: #176354;
            margin: 0;
            font-variant-numeric: tabular-nums;
        }

        .piste-score strong { font-size: 1.9rem; }

        .piste .piste-mesures {
            color: #425854;
            font-size: 0.9rem;
            margin: 0;
            padding-bottom: 0.65rem;
            border-bottom: 1px solid #d5dfd9;
        }

        .piste-preuve {
            background: #edf3ee;
            border-radius: 0.65rem;
            padding: 0.75rem;
            font-size: 0.9rem;
        }

        .piste-preuve p, .piste-detail p {
            color: #314741;
            margin: 0.25rem 0 0;
            font-size: 0.9rem;
        }

        .piste-detail p + p { margin-top: 0.55rem; }

        .blocs-grille { margin: 0; }

        .bloc-score {
            display: flex;
            justify-content: space-between;
            gap: 0.75rem;
            background: #edf3ee;
            border-radius: 0.65rem;
            padding: 0.65rem 0.85rem;
            color: #314741;
        }

        .bloc-score dd {
            margin: 0;
            color: #176354;
            font-weight: 700;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def score_francais(valeur: float) -> str:
    """Affiche un score avec deux décimales."""
    return f"{valeur:.2f}".replace(".", ",")


def carte_metier(metier: dict, libelles: dict) -> str:
    """Présente la première preuve et les éléments fournis par le moteur."""
    titre = escape(str(metier["title"]))
    score = score_francais(metier["score"])
    couverture = score_francais(metier["coverage"])
    affinite = score_francais(metier["affinity"])

    preuve = "<p>Aucun extrait du récit associé à cette piste.</p>"
    if metier["evidence"]:
        element = metier["evidence"][0]
        extrait = escape(str(element["segment"]))
        code = element["competency"]
        competence = escape(str(libelles.get(code, code)))
        similarite = score_francais(element["sim"])
        preuve = (
            f"<p>« {extrait} »</p>"
            f"<p>Rapproché de <strong>{competence}</strong>"
            f" · similarité {similarite}</p>"
        )

    forces = escape(", ".join(metier["strengths"])) or "Aucun point fort signalé."
    lacunes = escape(
        ", ".join(str(libelles.get(code, code)) for code in metier["gaps"])
    ) or "Aucune compétence à approfondir signalée."

    return (
        '<article class="piste">'
        f"<h2>{titre}</h2>"
        f'<p class="piste-score"><strong>{score}</strong> sur 1</p>'
        f'<p class="piste-mesures">Couverture {couverture} · Affinité {affinite}</p>'
        f'<div class="piste-preuve"><strong>Pourquoi cette piste ?</strong>{preuve}</div>'
        '<div class="piste-detail">'
        f"<p><strong>Points forts</strong><br>{forces}</p>"
        f"<p><strong>Compétences à approfondir</strong><br>{lacunes}</p>"
        "</div>"
        "</article>"
    )


def construire_export(metiers: list[dict], results: dict) -> str:
    """Exporte les pistes affichées et les scores du profil."""
    export = {
        "pistes": [
            {
                "metier": str(metier["title"]),
                "score": float(metier["score"]),
                "couverture": float(metier["coverage"]),
                "affinite": float(metier["affinity"]),
            }
            for metier in metiers
        ],
        "couverture_globale": float(results["global_coverage"]),
        "scores_par_bloc": {
            str(bloc): float(score)
            for bloc, score in results["block_scores"].items()
        },
    }
    return json.dumps(export, ensure_ascii=False, indent=2, allow_nan=False)


with st.container(key="resultats_page"):
    st.title("Vos pistes de métiers")
    ui.fake_banner()

    _answers, results = ui.require_results()
    metiers = results["job_ranking"][:3]
    scores_par_bloc = results["block_scores"]

    if metiers:
        catalogue = ui.get_reference()["competencies"]
        libelles = dict(zip(catalogue["competency_id"], catalogue["label"]))

        st.markdown(
            '<section class="pistes-grille" aria-label="Pistes de métiers">'
            + "".join(carte_metier(metier, libelles) for metier in metiers)
            + "</section>",
            unsafe_allow_html=True,
        )
        st.caption(
            "La couverture tient compte des compétences associées à chaque métier "
            "et de leur importance. L’affinité mesure la proximité du profil avec "
            "le métier selon le moteur. Ces deux valeurs contribuent au score."
        )
        st.page_link(
            "pages/3_Transparence.py",
            label="Comprendre le calcul des scores",
        )
    else:
        st.info("Votre profil contient trop peu d’éléments pour proposer un métier.")
        st.write(
            "Ajoutez un exemple concret. Expliquez ce que vous avez fait "
            "et ce que vous avez obtenu ou constaté."
        )

    if scores_par_bloc:
        st.subheader("Scores par famille de compétences")
        st.caption(f"Couverture globale · {results['global_coverage']:.0%}")

        # Toutes les familles partagent la même échelle, de 0 à 1.
        figure = viz.block_bars(scores_par_bloc)
        figure.update_traces(
            marker_color="#176354",
            text=[score_francais(score) for score in scores_par_bloc.values()],
        )
        figure.update_xaxes(title_text="Score sur 1")
        figure.update_yaxes(automargin=True)
        figure.update_layout(
            height=330,
            margin={"t": 12, "b": 45},
        )
        st.plotly_chart(
            figure,
            width="stretch",
            config={"displayModeBar": False},
        )

        # Les valeurs restent disponibles en texte sous le graphique.
        blocs_html = "".join(
            f'<div class="bloc-score"><dt>{escape(str(bloc))}</dt>'
            f"<dd>{score_francais(score)}</dd></div>"
            for bloc, score in scores_par_bloc.items()
        )
        st.markdown(
            f'<dl class="blocs-grille" aria-label="Scores sur 1">{blocs_html}</dl>',
            unsafe_allow_html=True,
        )

    st.divider()

    if metiers:
        st.download_button(
            "Télécharger mes résultats (JSON)",
            data=construire_export(metiers, results),
            file_name="reco-metiers-resultats.json",
            mime="application/json",
        )
        st.caption(
            "Le fichier contient les métiers proposés et les scores. "
            "Vos réponses et les extraits de votre récit sont exclus du téléchargement."
        )

    questionnaire, referentiel = st.columns(2)
    questionnaire.page_link(
        "pages/1_Questionnaire.py",
        label="Compléter mon profil" if metiers else "Compléter mon récit",
    )
    referentiel.page_link(
        "pages/4_Referentiel.py",
        label="Consulter le référentiel",
    )