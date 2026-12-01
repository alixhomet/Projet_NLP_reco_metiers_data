"""Présente les métiers, les compétences et la provenance du référentiel."""

import ui  # noqa: F401  (doit rester le premier import pour configurer sys.path)
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Référentiel | Reco métiers",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .stApp {
            background: #f8f7f3;
        }

        .st-key-catalogue {
            width: 100%;
            max-width: 72rem;
            margin-inline: auto;
        }

        .st-key-catalogue h1,
        .st-key-catalogue h2,
        .st-key-catalogue h3 {
            color: #132d29;
        }

        .st-key-catalogue h1 {
            font-size: clamp(2rem, 4vw, 3.2rem);
            letter-spacing: -0.045em;
        }

        .st-key-fiche_metier {
            padding: clamp(1rem, 3vw, 1.65rem);
            background: #e8f1eb;
            border: 1px solid #d5dfd9;
            border-radius: 1rem;
        }

        .st-key-fiche_metier p {
            max-width: 80ch;
            line-height: 1.65;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

IMPORTANCE = {
    3: "Au cœur du métier",
    2: "Associée au métier",
    1: "Transverse",
}

refs = ui.get_reference()
blocs = refs["blocks"].set_index("block_id")
metiers = refs["jobs"].sort_values("title").set_index("job_id")
liens = refs["job_competencies"]
competences = refs["competencies"].assign(
    famille=lambda table: table["block_id"].map(blocs["block_name"])
)


def afficher_metiers() -> None:
    """Affiche la fiche sélectionnée et ses compétences."""
    if metiers.empty:
        st.info("Aucune fiche métier disponible.")
        return

    metier_id = st.selectbox(
        "Choisir un métier",
        options=metiers.index.tolist(),
        format_func=metiers["title"].to_dict().__getitem__,
        key="referentiel_metier",
    )
    fiche = metiers.loc[metier_id]

    with st.container(key="fiche_metier"):
        st.subheader(fiche["title"])
        description = fiche["description"]
        if pd.notna(description) and str(description).strip():
            st.write(description)
        else:
            st.caption("Description indisponible.")

    selection = liens.loc[liens["job_id"] == metier_id].merge(
        competences[["competency_id", "label", "famille"]],
        on="competency_id",
    )

    st.subheader("Compétences du métier")
    if selection.empty:
        st.info("Aucune compétence associée à cette fiche.")
        return

    selection["importance"] = pd.to_numeric(selection["importance"], errors="coerce")
    selection = selection.sort_values(
        ["importance", "label"], ascending=[False, True]
    )
    selection["importance"] = (
        selection["importance"].map(IMPORTANCE).fillna("Non renseignée")
    )

    st.caption(
        "Les compétences au cœur du métier pèsent davantage "
        "dans le calcul de sa couverture."
    )
    st.dataframe(
        selection[["label", "famille", "importance"]].rename(
            columns={
                "label": "Compétence",
                "famille": "Famille",
                "importance": "Place dans le métier",
            }
        ),
        hide_index=True,
        width="stretch",
    )


def afficher_competences() -> None:
    """Affiche les filtres au-dessus des compétences correspondantes."""
    recherche, familles = st.columns([1.2, 1], gap="medium")

    mot = recherche.text_input(
        "Chercher une compétence",
        placeholder="Ex. tableau de bord",
        key="referentiel_recherche",
    ).strip()
    bloc_id = familles.selectbox(
        "Famille de compétences",
        options=[None, *blocs.index],
        format_func=lambda choix: (
            "Toutes les familles" if choix is None else blocs.at[choix, "block_name"]
        ),
        key="referentiel_famille",
    )

    selection = competences
    if bloc_id is not None:
        description = blocs.at[bloc_id, "description"]
        if pd.notna(description) and str(description).strip():
            st.caption(description)
        selection = selection.loc[selection["block_id"] == bloc_id]

    if mot:
        correspondances = selection[["label", "description", "keywords"]].apply(
            lambda serie: serie.str.contains(mot, case=False, regex=False, na=False)
        )
        selection = selection.loc[correspondances.any(axis=1)]

    if selection.empty:
        st.info("Aucune compétence trouvée. Essayez un autre mot ou une autre famille.")
        return

    total = len(selection)
    st.caption(f"{total} compétence affichée" if total == 1 else f"{total} compétences affichées")
    st.dataframe(
        selection.sort_values("label")[["label", "description"]].rename(
            columns={"label": "Compétence", "description": "En quoi elle consiste"}
        ),
        hide_index=True,
        width="stretch",
    )


with st.container(key="catalogue"):
    st.title("Référentiel des métiers de la donnée")
    st.caption(
        f"{len(metiers)} métiers · {len(competences)} compétences · "
        f"{len(blocs)} familles"
    )

    onglet_metiers, onglet_competences = st.tabs(["Métiers", "Compétences"])

    with onglet_metiers:
        afficher_metiers()

    with onglet_competences:
        afficher_competences()

    st.divider()
    st.caption(
        "Référentiel construit à partir du ROME 4.0 de France Travail, "
        "version 62. Données téléchargées sur data.gouv.fr le 22 novembre 2026. "
        "Licence Ouverte, selon la documentation du projet."
    )
    st.page_link("pages/1_Questionnaire.py", label="Décrire mon expérience")