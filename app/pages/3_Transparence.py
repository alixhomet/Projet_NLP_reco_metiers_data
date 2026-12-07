"""Explique les calculs du moteur et permet de tester ses réglages."""

import ui  # noqa: F401  (doit rester le premier import pour configurer sys.path)
from math import isfinite

import pandas as pd
import streamlit as st

from src import config, recommend, viz

st.set_page_config(
    page_title="Transparence | Reco métiers",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .stApp { background: #f8f7f3; }

        .st-key-methode h1,
        .st-key-methode h2,
        .st-key-methode h3 {
            color: #132d29;
        }

        .st-key-calcul_exemple {
            background: #e8f1eb;
            border: 1px solid #d5dfd9;
            border-radius: 0.9rem;
            padding: 1rem 1.25rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def nombre(valeur: float) -> str:
    """Affiche un nombre avec une virgule décimale."""
    return f"{valeur:.2f}".replace(".", ",")


def rapprochements_principaux(matrice: dict) -> list:
    """Garde la meilleure similarité par compétence, puis les trois plus élevées."""
    meilleurs = {}

    for passage, valeurs in zip(matrice["rows"], matrice["values"]):
        for code, valeur in zip(matrice["cols"], valeurs):
            if pd.isna(valeur):
                continue

            similarite = float(valeur)
            if not isfinite(similarite):
                continue

            precedent = meilleurs.get(code)
            if precedent is None or similarite > precedent[1]:
                meilleurs[code] = (passage, similarite)

    return sorted(
        meilleurs.items(),
        key=lambda element: element[1][1],
        reverse=True,
    )[:3]


with st.container(key="methode"):
    st.title("Du récit au score")
    st.write(
        "Découvrez comment l’application compare votre récit aux compétences "
        "du référentiel et calcule les scores de vos pistes de métiers."
    )
    ui.fake_banner()

    answers, results = ui.require_results()
    refs = ui.get_reference()

    # Ces réglages correspondent aux résultats actuellement affichés.
    params = dict(config.DEFAULT_PARAMS)
    if st.session_state.get("transparence_resultats") is results:
        params.update(st.session_state.get("transparence_params", {}))

    seuil_bas = params["tau_low"]
    seuil_haut = params["tau_high"]
    alpha = params["alpha"]

    if st.session_state.pop("transparence_confirmation", False):
        st.success("Scores recalculés. La page Résultats est à jour.")

    st.header("Comment le score est calculé")

    gauche, droite = st.columns(2, gap="medium")
    with gauche:
        with st.container(border=True):
            st.subheader("1. Comparer les textes")
            st.write(
                "SBERT transforme chaque passage et chaque description de "
                "compétence en vecteurs. Le cosinus mesure leur proximité."
            )
            st.latex(
                r"\operatorname{sim}(p,c)="
                r"\frac{\mathbf p\cdot\mathbf c}"
                r"{\lVert\mathbf p\rVert\,\lVert\mathbf c\rVert}"
            )
            st.caption(
                "Pour chaque compétence, le moteur retient la similarité "
                "la plus élevée parmi les passages du récit."
            )

    with droite:
        with st.container(border=True):
            st.subheader("2. Recalibrer la similarité")
            st.write(
                f"À {nombre(seuil_bas)} ou en dessous, la valeur devient 0. "
                f"À {nombre(seuil_haut)} ou au-dessus, elle devient 1."
            )
            st.latex(
                r"s'(c)=\operatorname{clip}\left("
                r"\frac{\operatorname{sim}(c)-\tau_{\mathrm{bas}}}"
                r"{\tau_{\mathrm{haut}}-\tau_{\mathrm{bas}}},\,0,\,1\right)"
            )
            st.caption("Entre les deux seuils, la valeur augmente proportionnellement.")

    gauche, droite = st.columns(2, gap="medium")
    with gauche:
        with st.container(border=True):
            st.subheader("3. Calculer la couverture")
            st.write(
                "Les compétences au cœur du métier pèsent davantage dans "
                "la moyenne. Un outil coché peut relever le score d’une "
                "compétence associée jusqu’au plancher κ."
            )
            st.latex(
                r"\mathrm{Couverture}_j="
                r"\frac{\sum_c w_{jc}\,s_{\mathrm{utilis\acute e}}(c)}"
                r"{\sum_c w_{jc}}"
            )
            st.caption(
                "Le poids de la compétence c pour le métier j est noté w. "
                "La valeur utilisée inclut le plancher lié aux outils s’il s’applique."
            )

    with droite:
        with st.container(border=True):
            st.subheader("4. Combiner couverture et affinité")
            st.write(
                "L’affinité mesure la proximité entre le texte du profil "
                "et la description du métier. Le score la combine avec la couverture."
            )
            st.latex(
                r"\mathrm{Score}_j="
                r"\alpha\,\mathrm{Couverture}_j"
                r"+(1-\alpha)\,\mathrm{Affinit\acute e}_j"
            )
            st.caption(
                f"Poids actuels · {alpha:.0%} pour la couverture "
                f"et {1 - alpha:.0%} pour l’affinité."
            )

    with st.container(key="calcul_exemple"):
        st.markdown("**Exemple chiffré**")
        exemple = alpha * 0.40 + (1 - alpha) * 0.60
        st.write(
            f"{alpha:.0%} × 0,40 de couverture "
            f"+ {1 - alpha:.0%} × 0,60 d’affinité "
            f"= **{nombre(exemple)}**."
        )
        st.caption("La couverture et l’affinité de cet exemple sont illustratives.")

    st.header("Les rapprochements de votre récit")

    catalogue = refs["competencies"]
    libelles = dict(zip(catalogue["competency_id"], catalogue["label"]))
    matrice = results["similarity_matrix"]
    rapprochements = rapprochements_principaux(matrice)

    if rapprochements:
        st.caption(
            "Chaque carte montre la meilleure similarité trouvée pour une "
            "compétence, puis sa valeur recalibrée avant l’effet éventuel des outils."
        )
        colonnes = st.columns(len(rapprochements), gap="medium")

        for colonne, (code, (passage, similarite)) in zip(colonnes, rapprochements):
            recalibree = (similarite - seuil_bas) / (seuil_haut - seuil_bas)
            recalibree = min(1.0, max(0.0, recalibree))

            with colonne.container(border=True):
                st.markdown(f"**{libelles.get(code, code)}**")
                st.caption(f"Passage analysé · {passage}")
                st.markdown(f"**{nombre(similarite)} → {nombre(recalibree)}**")
                st.caption("Similarité brute → valeur recalibrée")

        # On garde les compétences présentées dans les cartes pour éviter
        # une carte trop large avec toutes les colonnes du référentiel.
        codes = [code for code, _ in rapprochements]
        positions = {code: index for index, code in enumerate(matrice["cols"])}
        indices = [positions[code] for code in codes]
        extrait = {
            "rows": matrice["rows"],
            "cols": codes,
            "values": [
                [ligne[index] for index in indices]
                for ligne in matrice["values"]
            ],
        }

        st.subheader("Carte de similarité")
        st.caption(
            "P1 désigne le premier passage analysé, P2 le deuxième, etc. "
            "Survolez une case pour lire le cosinus brut avant recalibrage."
        )

        figure = viz.similarity_heatmap(extrait, libelles)
        figure.update_traces(
            zmin=-1,
            zmax=1,
            colorscale="RdBu",
            colorbar={"title": "Cosinus"},
            hovertemplate=(
                "Passage %{y}<br>"
                "%{x}<br>"
                "Similarité cosinus %{z:.2f}<extra></extra>"
            ),
        )
        figure.update_xaxes(tickangle=0, automargin=True)
        figure.update_yaxes(title_text="Passages analysés", type="category")
        figure.update_layout(
            height=min(540, max(260, 110 + 32 * len(extrait["rows"]))),
            margin={"t": 15, "b": 70},
        )
        st.plotly_chart(
            figure,
            width="stretch",
            config={"displayModeBar": False},
        )
    else:
        st.info("Aucun rapprochement de texte à afficher pour cette analyse.")

    st.header("Les scores de vos pistes")
    classement = results["job_ranking"][:3]

    if classement:
        tableau = pd.DataFrame(
            [
                {
                    "Métier": metier["title"],
                    "Couverture": metier["coverage"],
                    "Affinité": metier["affinity"],
                    "Score du moteur": metier["score"],
                }
                for metier in classement
            ]
        )
        st.dataframe(
            tableau,
            hide_index=True,
            width="stretch",
            column_config={
                colonne: st.column_config.NumberColumn(format="%.2f")
                for colonne in ("Couverture", "Affinité", "Score du moteur")
            },
        )
    else:
        st.info("Aucun métier proposé avec les réglages actuels.")
        st.page_link("pages/1_Questionnaire.py", label="Compléter mon récit")

    st.page_link("pages/2_Resultats.py", label="Revenir à mes résultats")

    st.divider()
    st.header("Tester les réglages")
    st.caption("Cliquez sur Appliquer pour recalculer les scores avec le même questionnaire.")

    with st.form("reglages_transparence_4b"):
        autonomie, outils, garde_fou = st.columns(3, gap="medium")

        nouveau_lambda = autonomie.slider(
            "Poids de l’auto-évaluation (λ)",
            min_value=0.0,
            max_value=1.0,
            value=float(params["lambda_"]),
            step=0.01,
            help="Agit sur le score d’une famille si une note est renseignée.",
        )
        nouveau_kappa = outils.slider(
            "Plancher des outils (κ)",
            min_value=0.0,
            max_value=1.0,
            value=float(params["kappa"]),
            step=0.01,
            help="Fixe une valeur minimale pour une compétence liée à un outil coché.",
        )
        nouveau_seuil = garde_fou.slider(
            "Score minimal pour proposer des pistes",
            min_value=0.0,
            max_value=1.0,
            value=float(params["guard_threshold"]),
            step=0.01,
            help="Le moteur peut s’abstenir si le score de la première piste est trop bas.",
        )
        appliquer = st.form_submit_button("Appliquer", type="primary")

    if appliquer:
        nouveaux_params = {
            **params,
            "lambda_": nouveau_lambda,
            "kappa": nouveau_kappa,
            "guard_threshold": nouveau_seuil,
        }

        with st.spinner("Recalcul des scores…"):
            nouveaux_resultats = recommend.run_engine(answers, refs, nouveaux_params)

        # La page Résultats retrouve le même classement en revenant dessus.
        st.session_state["results"] = nouveaux_resultats
        st.session_state["transparence_resultats"] = nouveaux_resultats
        st.session_state["transparence_params"] = nouveaux_params
        st.session_state["transparence_confirmation"] = True
        st.rerun()