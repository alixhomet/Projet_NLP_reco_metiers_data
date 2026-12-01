"""Encodage SBERT avec cache disque (.cache/, invalidé par un hash des CSV).

Propriétaire : P2 (NLP). Contrat avec P3 (scoring) :
- `encode(textes, model)` -> matrice (n_textes, dim), vecteurs de norme 1 : le produit
  scalaire de deux lignes est donc directement leur cosinus ;
- `encode_reference(refs, model)` -> {"competencies": (n_comp, dim), "jobs": (n_jobs, dim)},
  lignes dans le même ordre que `competencies.csv` et `jobs.csv`.

Comment brancher (vérifié le 2026-12-01 sur le référentiel réel : 70 compétences, 14 métiers) :

- P3, dans `scoring.py` : code testé dans `docs/transmission_P2_vers_P3.md`. En bref, `compute_scores`
  calcule `ref = encode_reference(refs)` une fois, puis `_similarities` et `_affinity_raw` reçoivent `ref`
  (au lieu de `comp_ids` et `job_ids`) et font `encode(textes) @ ref["competencies"].T` et
  `encode([texte_complet]) @ ref["jobs"].T`. L'ordre des lignes est celui des CSV, donc celui de
  `comp_ids` et `job_ids` dans `compute_scores`.
- P3 : `encode(textes)` sans modèle suffit, `get_model()` est mémorisé (une seule charge par processus).
  `run_engine(answers, refs, params)` reste donc appelable depuis l'app sans lui passer de modèle.
- P4, dans l'app : rien à brancher pour le modèle. Le premier appel du moteur charge SBERT (environ 30 s
  sur un poste de développement), les suivants non, y compris quand la page Transparence relance le
  moteur à chaque curseur. Pour que cette attente ne tombe pas sur le premier clic d'un utilisateur,
  appeler `get_model()` au démarrage de l'app (par exemple dans `st.cache_resource`). Le cache disque
  `.cache/` évite de recalculer le référentiel entre deux lancements, mais pas de recharger le modèle.
- Limite : au-delà de 128 tokens (environ 90 mots) le modèle ignore la suite du texte. Les
  compétences (17 à 31 tokens) ne sont pas concernées ; les descriptions de métiers le sont (P1),
  et le texte complet d'un profil peut l'être (P3 : à surveiller pour l'affinité globale).
"""
import hashlib
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import config


def reference_hash(path: Path = config.REFERENCE_DIR) -> str:
    """Hash du contenu des CSV du référentiel : clé d'invalidation du cache."""
    digest = hashlib.sha256()
    for csv in sorted(Path(path).glob("*.csv")):
        digest.update(csv.name.encode() + csv.read_bytes())
    return digest.hexdigest()[:16]


@lru_cache(maxsize=2)
def get_model(name: str = config.MODEL_NAME):
    """Charge le modèle SentenceTransformer, une seule fois par processus.

    Mémorisé ici et non dans Streamlit : le moteur (src/) appelle `encode` sans recevoir de modèle,
    et sans cette mémorisation chaque appel rechargerait SBERT (environ 30 s).
    """
    # Import différé : le reste du projet (et les tests) tourne sans sentence-transformers.
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(name)


def encode(texts: list[str], model=None) -> np.ndarray:
    """Encode des textes en matrice (n_textes, dim), vecteurs normalisés."""
    model = model or get_model()
    if not texts:  # une liste vide doit donner une matrice (0, dim), pas une erreur
        # sentence-transformers 6 a renommé la méthode ; TfidfModele et les faux modèles gardent l'ancien nom.
        dim = getattr(model, "get_embedding_dimension", model.get_sentence_embedding_dimension)()
        return np.zeros((0, dim), dtype=np.float32)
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

    Changer de modèle, modifier un CSV du référentiel ou changer les textes encodés recalcule
    tout, sans jamais servir un cache périmé.
    """
    texts = reference_texts(refs)
    # Le dossier dépend du modèle, du hash des CSV ET des textes réellement encodés :
    # changer la façon de construire le texte (voir reference_texts) invalide aussi le cache.
    empreinte = hashlib.sha256("|".join(t for k in sorted(texts) for t in texts[k]).encode()).hexdigest()[:8]
    folder = Path(cache_dir) / model_name.replace("/", "_") / f"{reference_hash(reference_dir)}_{empreinte}"
    files = {key: folder / f"{key}.npy" for key in texts}

    if all(f.exists() for f in files.values()):
        return {key: np.load(f) for key, f in files.items()}

    model = model or get_model(model_name)
    folder.mkdir(parents=True, exist_ok=True)
    result = {key: encode(texts[key], model) for key in texts}
    for key, f in files.items():
        np.save(f, result[key])
    return result


class TfidfModele:
    """Baseline TF-IDF : même interface que SentenceTransformer (`encode`, dimension),
    donc utilisable partout où l'on passe un modèle (`encode`, `encode_reference`).

    Ne capte que les mots exacts, pas le sens : sert de point de comparaison pour SBERT.
    Utiliser `model_name="tfidf"` avec `encode_reference` pour séparer son cache de celui de SBERT.
    """

    def __init__(self, corpus: list[str]):
        from sklearn.feature_extraction.text import TfidfVectorizer
        # strip_accents : « données » et « donnees » comptent pour le même mot.
        self.vectorizer = TfidfVectorizer(strip_accents="unicode").fit(corpus)

    def get_sentence_embedding_dimension(self) -> int:
        return len(self.vectorizer.vocabulary_)

    def encode(self, texts, normalize_embeddings=True, convert_to_numpy=True):
        # TfidfVectorizer normalise déjà chaque ligne (norme 1) : le produit scalaire = cosinus.
        return self.vectorizer.transform(texts).toarray()
