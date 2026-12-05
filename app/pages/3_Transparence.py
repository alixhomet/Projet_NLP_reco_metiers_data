"""Explique les calculs et permet de tester les réglages du moteur."""

import ui  # noqa: F401  (doit rester le premier import pour configurer sys.path)
from math import isfinite

import pandas as pd
import streamlit as st

from src import config, recommend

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
        .st-key-methode h1, .st-key-methode h2, .st-key-methode h3 {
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
    """Retient le meilleur passage de chaque compétence, puis les trois premiers."""
    meilleurs = {}

    for passage, valeurs in enumerate(matrice["values"], start=1):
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
        "Découvrez comment un passage de votre récit est rapproché d’une "
        "compétence et comment le moteur calcule les scores des métiers."
    )
    ui.fake_banner()

    answers, results = ui.require_results()
    refs = ui.get_reference()

    params = dict(config.DEFAULT_PARAMS)
    if st.session_state.get("transparence_resultats") is results:
        params.update(st.session_state["transparence_params"])

    seuil_bas = params["tau_low"]
    seuil_haut = params["tau_high"]
    alpha = params["alpha"]
    poids_likert = params["lambda_"]
    plancher_outil = params["kappa"]
    seuil_garde_fou = params["guard_threshold"]

    if st.session_state.pop("transparence_confirmation", False):
        st.success("Scores recalculés. La page Résultats est à jour.")

    st.header("Comment le score est calculé")

    gauche, droite = st.columns(2, gap="medium")
    with gauche:
        with st.container(border=True):
            st.subheader("1. Comparer les textes")
            st.write(
                "Le modèle NLP représente un passage et une description de "
                "compétence par des vecteurs. Le cosinus mesure leur proximité."
            )
            st.latex(
                r"\operatorname{sim}(p,c)="
                r"\frac{\mathbf p\cdot\mathbf c}"
                r"{\lVert\mathbf p\rVert\,\lVert\mathbf c\rVert}"
            )

    with droite:
        with st.container(border=True):
            st.subheader("2. Recalibrer la similarité")
            st.write(
                f"À {nombre(seuil_bas)} ou en dessous, la valeur devient 0. "
                f"À {nombre(seuil_haut)} ou au-dessus, elle devient 1."
            )
            st.latex(
                r"s'=\operatorname{clip}\left("
                r"\frac{s-\tau_{\mathrm{bas}}}"
                r"{\tau_{\mathrm{haut}}-\tau_{\mathrm{bas}}},0,1\right)"
            )

    gauche, droite = st.columns(2, gap="medium")
    with gauche:
        with st.container(border=True):
            st.subheader("3. Calculer la couverture")
            st.write(
                "Les compétences au cœur du métier pèsent davantage dans "
                "la moyenne. Un outil coché peut relever la valeur d’une "
                "compétence associée jusqu’au plancher κ."
            )
            st.latex(
                r"\mathrm{Couverture}_j="
                r"\frac{\sum_c w_{jc}\,s'(c)}{\sum_c w_{jc}}"
            )
            st.caption(
                "Le poids de la compétence c pour le métier j est noté w. "
                "La valeur s′ tient compte du plancher lorsqu’il s’applique."
            )

    with droite:
        with st.container(border=True):
            st.subheader("4. Combiner couverture et affinité")
            st.write(
                f"Dans le score de base, la couverture pèse {alpha:.0%} "
                f"et l’affinité {1 - alpha:.0%}."
            )
            st.latex(
                r"\mathrm{Score}_{\mathrm{base}}="
                r"\alpha\,\mathrm{Couverture}"
                r"+(1-\alpha)\,\mathrm{Affinité}"
            )

    with st.container(key="calcul_exemple"):
        st.markdown("**Exemple de score de base**")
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
    rapprochements = rapprochements_principaux(results["similarity_matrix"])

    if rapprochements:
        st.caption(
            "Les trois similarités brutes les plus élevées, avec un passage "
            "par compétence. Les valeurs recalibrées sont affichées avant "
            "l’ajustement éventuel lié aux outils cochés."
        )
        colonnes = st.columns(len(rapprochements), gap="medium")
        for colonne, (code, (passage, similarite)) in zip(colonnes, rapprochements):
            recalibree = (similarite - seuil_bas) / (seuil_haut - seuil_bas)
            recalibree = min(1.0, max(0.0, recalibree))

            with colonne.container(border=True):
                st.markdown(f"**{libelles.get(code, code)}**")
                st.caption(f"Passage {passage} du récit")
                st.markdown(f"**{nombre(similarite)} → {nombre(recalibree)}**")
                st.caption("Similarité brute → valeur recalibrée")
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
        st.info("Aucun métier proposé pour cette analyse.")

    st.page_link("pages/2_Resultats.py", label="Revenir à mes résultats")

    st.divider()
    st.header("Tester les réglages")
    st.caption(
        "Le moteur recalcule les résultats à partir du même questionnaire "
        "lorsque vous cliquez sur Appliquer."
    )

    with st.form("reglages_transparence_4b"):
        autonomie, outils, garde_fou = st.columns(3, gap="medium")
        nouveau_lambda = autonomie.slider(
            "Poids de l’auto-évaluation (λ)",
            0.0, 1.0, float(poids_likert), 0.01,
            help="Agit sur le score d’un bloc quand une auto-évaluation est renseignée.",
        )
        nouveau_kappa = outils.slider(
            "Plancher des outils (κ)",
            0.0, 1.0, float(plancher_outil), 0.01,
            help="Valeur minimale pour une compétence associée à un outil coché.",
        )
        nouveau_seuil = garde_fou.slider(
            "Score minimal pour proposer des pistes",
            0.0, 1.0, float(seuil_garde_fou), 0.01,
            help="Si le score de la première piste est inférieur à ce seuil, "
                 "le moteur ne propose aucun métier.",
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

        st.session_state["results"] = nouveaux_resultats
        st.session_state["transparence_resultats"] = nouveaux_resultats
        st.session_state["transparence_params"] = nouveaux_params
        st.session_state["transparence_confirmation"] = True
        st.rerun()