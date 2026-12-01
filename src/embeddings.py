"""Encodage SBERT avec cache disque (.cache/, invalidé par un hash des CSV).

Propriétaire : P2 (NLP). Contrat avec P3 (scoring) :
- `encode(textes, model)` -> matrice (n_textes, dim), vecteurs de norme 1 : le produit
  scalaire de deux lignes est donc directement leur cosinus ;
- `encode_reference(refs, model)` -> {"competencies": (n_comp, dim), "jobs": (n_jobs, dim)},
  lignes dans le même ordre que `competencies.csv` et `jobs.csv`.
"""
import hashlib
from pathlib import Path

import numpy as np

from . import config


def reference_hash(path: Path = config.REFERENCE_DIR) -> str:
    """Hash du contenu des CSV du référentiel : clé d'invalidation du cache."""
    digest = hashlib.sha256()
    for csv in sorted(Path(path).glob("*.csv")):
        digest.update(csv.name.encode() + csv.read_bytes())
    return digest.hexdigest()[:16]


def get_model(name: str = config.MODEL_NAME):
    """Charge le modèle SentenceTransformer (côté app : l'envelopper dans st.cache_resource)."""
    # Import différé : le reste du projet (et les tests) tourne sans sentence-transformers.
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(name)


def encode(texts: list[str], model=None) -> np.ndarray:
    """Encode des textes en matrice (n_textes, dim), vecteurs normalisés."""
    model = model or get_model()
    if not texts:  # une liste vide doit donner une matrice (0, dim), pas une erreur
        return np.zeros((0, model.get_sentence_embedding_dimension()), dtype=np.float32)
    return np.asarray(model.encode(list(texts), normalize_embeddings=True, convert_to_numpy=True),
                      dtype=np.float32)


def reference_texts(refs: dict) -> dict[str, list[str]]:
    """Textes à encoder, dans l'ordre des CSV : description des compétences et des métiers.

    Hypothèse de la conception : une phrase descriptive donne de meilleurs embeddings qu'un
    libellé seul. Le notebook 02 compare cette option à « libellé + description ».
    """
    return {
        "competencies": refs["competencies"]["description"].tolist(),
        "jobs": refs["jobs"]["description"].tolist(),
    }


def encode_reference(refs: dict, model=None, model_name: str = config.MODEL_NAME,
                     cache_dir: Path = config.CACHE_DIR,
                     reference_dir: Path = config.REFERENCE_DIR) -> dict[str, np.ndarray]:
    """Embeddings des compétences et des métiers, lus dans .cache/<modèle>/<hash>/*.npy si
    présents, sinon calculés puis écrits.

    Le dossier dépend du modèle ET du hash des CSV : changer de modèle ou modifier un CSV
    du référentiel recalcule tout, sans jamais servir un cache périmé.
    """
    folder = Path(cache_dir) / model_name.replace("/", "_") / reference_hash(reference_dir)
    texts = reference_texts(refs)
    files = {key: folder / f"{key}.npy" for key in texts}

    if all(f.exists() for f in files.values()):
        return {key: np.load(f) for key, f in files.items()}

    model = model or get_model(model_name)
    folder.mkdir(parents=True, exist_ok=True)
    result = {key: encode(texts[key], model) for key in texts}
    for key, f in files.items():
        np.save(f, result[key])
    return result
