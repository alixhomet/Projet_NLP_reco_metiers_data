
"""Scoring : similarités SBERT, calibration, scores de bloc et couverture.

Propriétaire : P3 (Scoring).

Les similarités sont calculées à partir des embeddings normalisés
fournis par P2. Les formules de scoring suivent docs/conception.md.
"""

import numpy as np

from . import config, embeddings, storage
from .preprocess import extract_segments


def merged_params(params: dict | None) -> dict:
    """Paramètres par défaut, surchargés par ceux de l'appelant."""
    return {**config.DEFAULT_PARAMS, **(params or {})}


def calibrate(sim, tau_low: float, tau_high: float):
    """Calibration linéaire des similarités dans [0, 1]."""
    return np.clip(
        (np.asarray(sim, dtype=float) - tau_low)
        / (tau_high - tau_low),
        0.0,
        1.0,
    )


def global_coverage(
    block_scores: dict[str, float],
    weights: dict[str, float] | None = None,
) -> float:
    """Couverture globale pondérée des blocs."""
    if not block_scores:
        return 0.0

    w = {
        b: (weights or {}).get(b, 1.0)
        for b in block_scores
    }

    return (
        sum(w[b] * v for b, v in block_scores.items())
        / sum(w.values())
    )


def _similarities(
    segments: list[dict],
    ref: dict,
) -> np.ndarray:
    """Matrice de cosinus : segments x compétences."""
    if not segments:
        return np.zeros(
            (0, ref["competencies"].shape[0])
        )

    texts = [seg["text"] for seg in segments]
    segment_embeddings = embeddings.encode(texts)

    return segment_embeddings @ ref["competencies"].T


def _affinity_raw(
    text: str,
    ref: dict,
) -> np.ndarray:
    """Similarité brute entre le profil complet et chaque métier."""
    if not text:
        return np.zeros(ref["jobs"].shape[0])

    profile_embedding = embeddings.encode([text])

    return (profile_embedding @ ref["jobs"].T)[0]


def compute_scores(
    answers: dict,
    refs: dict,
    params: dict | None = None,
) -> dict:
    """Calcule les scores intermédiaires d'un profil.

    Le contrat de sortie reste identique pour recommend.py
    et l'application Streamlit.
    """
    p = merged_params(params)

    comps = refs["competencies"]
    blocks = refs["blocks"]
    jc = refs["job_competencies"]

    comp_ids = list(comps["competency_id"])

    # Embeddings du référentiel fournis par P2.
    # Le cache évite de les recalculer à chaque appel.
    ref = embeddings.encode_reference(refs)

    # 1. Similarités brutes entre segments et compétences.
    segments = extract_segments(answers)
    sim_matrix = _similarities(segments, ref)

    if len(segments):
        sims = sim_matrix.max(axis=0)
        best = sim_matrix.argmax(axis=0)
    else:
        sims = np.zeros(len(comp_ids))
        best = None

    # 2. Calibration des similarités.
    s = calibrate(
        sims,
        p["tau_low"],
        p["tau_high"],
    )

    # 3. Plancher des compétences associées aux outils cochés.
    tools = {
        t.lower()
        for t in answers.get("tools", [])
    }

    for i, kw in enumerate(comps["keywords"]):
        keywords = {
            k.strip().lower()
            for k in kw.split(";")
        }

        if tools & keywords:
            s[i] = max(s[i], p["kappa"])

    comp_scores = dict(zip(comp_ids, s))

    # 4. Scores de bloc avec auto-évaluation Likert.
    likert_by_block = {
        b: answers.get("likert", {}).get(k)
        for k, b in storage.likert_blocks().items()
    }

    block_scores = {}

    for b in blocks.itertuples():
        ids = comps.loc[
            comps["block_id"] == b.block_id,
            "competency_id",
        ]

        mean = float(
            np.mean([comp_scores[c] for c in ids])
        )

        L = likert_by_block.get(b.block_id)

        block_scores[b.block_name] = (
            mean
            if L is None
            else (
                (1 - p["lambda_"]) * mean
                + p["lambda_"] * (L - 1) / 4
            )
        )

    # 5. Couverture par métier et affinité globale.
    job_ids = list(refs["jobs"]["job_id"])

    text = " ".join(
        seg["text"] for seg in segments
    )

    affinity = calibrate(
        _affinity_raw(text, ref),
        p["tau_low"],
        p["tau_high"],
    )

    jobs = {}

    for j, aff in zip(job_ids, affinity):
        rows = jc[jc["job_id"] == j]

        cov = sum(
            w * comp_scores[c]
            for c, w in zip(
                rows["competency_id"],
                rows["importance"],
            )
        ) / rows["importance"].sum()

        jobs[j] = {
            "coverage": float(cov),
            "affinity": float(aff),
        }

    # 6. Contrat de sortie inchangé.
    return {
        "segments": segments,

        "comp_scores": {
            c: float(v)
            for c, v in comp_scores.items()
        },

        "comp_sims": dict(
            zip(comp_ids, map(float, sims))
        ),

        "block_scores": block_scores,

        "global_coverage": global_coverage(
            block_scores
        ),

        "jobs": jobs,

        "evidence": {
            c: {
                "segment": segments[best[i]]["text"],
                "sim": float(sims[i]),
            }
            for i, c in enumerate(comp_ids)
        } if best is not None else {},

        "similarity_matrix": {
            "rows": [
                seg["id"] for seg in segments
            ],
            "cols": comp_ids,
            "values": sim_matrix.round(4).tolist(),
        },

        "max_sim": (
            float(sims.max())
            if len(segments)
            else 0.0
        ),
    }
