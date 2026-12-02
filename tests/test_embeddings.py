"""Tests du cache d'embeddings, avec un faux modèle (pas de téléchargement, rapide)."""
import shutil
import sys
import types

import numpy as np
import pytest

from src import config, embeddings
from src.data_loader import load_reference


class FauxModele:
    """Imite SentenceTransformer : vecteurs déterministes issus du texte, normalisés."""
    def __init__(self):
        self.appels = 0

    def get_sentence_embedding_dimension(self):
        return 8

    def encode(self, texts, normalize_embeddings=True, convert_to_numpy=True):
        self.appels += 1
        rng = [np.random.default_rng(abs(hash(t)) % 2**32).normal(size=8) for t in texts]
        m = np.array(rng)
        return m / np.linalg.norm(m, axis=1, keepdims=True)


def copie_referentiel(tmp_path):
    dossier = tmp_path / "reference"
    shutil.copytree(config.REFERENCE_DIR, dossier)
    return dossier


def test_forme_et_ordre(tmp_path):
    refs = load_reference()
    res = embeddings.encode_reference(refs, FauxModele(), cache_dir=tmp_path)
    assert res["competencies"].shape == (len(refs["competencies"]), 8)
    assert res["jobs"].shape == (len(refs["jobs"]), 8)
    # vecteurs de norme 1 : le produit scalaire est le cosinus, borné par 1
    assert np.allclose(np.linalg.norm(res["competencies"], axis=1), 1, atol=1e-5)


def test_cache_relu_sans_recalcul(tmp_path):
    refs, modele = load_reference(), FauxModele()
    a = embeddings.encode_reference(refs, modele, cache_dir=tmp_path)
    appels = modele.appels
    b = embeddings.encode_reference(refs, modele, cache_dir=tmp_path)
    assert modele.appels == appels  # deuxième appel : lu sur disque, le modèle n'est pas relancé
    assert np.array_equal(a["jobs"], b["jobs"])  # résultat déterministe


def test_modifier_un_csv_recalcule(tmp_path):
    dossier, modele = copie_referentiel(tmp_path), FauxModele()
    refs = load_reference(dossier)
    embeddings.encode_reference(refs, modele, cache_dir=tmp_path / "c", reference_dir=dossier)
    appels = modele.appels
    csv = dossier / "jobs.csv"
    csv.write_text(csv.read_text(encoding="utf8") + "\n", encoding="utf8")  # le hash change
    embeddings.encode_reference(refs, modele, cache_dir=tmp_path / "c", reference_dir=dossier)
    assert modele.appels > appels


def test_encode_liste_vide():
    assert embeddings.encode([], FauxModele()).shape == (0, 8)


def test_changer_le_texte_encode_invalide_le_cache(tmp_path, monkeypatch):
    refs, modele = load_reference(), FauxModele()
    embeddings.encode_reference(refs, modele, cache_dir=tmp_path)
    appels = modele.appels
    original = embeddings.reference_texts
    # on simule un autre choix de texte (libellé + description) sans toucher aux CSV
    monkeypatch.setattr(embeddings, "reference_texts", lambda r: {
        k: ["X " + t for t in v] for k, v in original(r).items()})
    embeddings.encode_reference(refs, modele, cache_dir=tmp_path)
    assert modele.appels > appels


def test_get_model_charge_le_modele_une_seule_fois(monkeypatch):
    """Le moteur appelle encode() sans passer de modèle (l'app ne le lui donne pas) :
    get_model ne doit pas recharger SBERT (environ 30 s) à chaque appel."""
    charges = []

    class FauxSBERT:
        def __init__(self, name):
            charges.append(name)

    monkeypatch.setitem(sys.modules, "sentence_transformers",
                        types.SimpleNamespace(SentenceTransformer=FauxSBERT))
    embeddings.get_model.cache_clear()
    assert embeddings.get_model() is embeddings.get_model()
    assert len(charges) == 1
    embeddings.get_model.cache_clear()  # ne laisse pas le faux modèle en mémoire aux autres tests


def test_descriptions_du_referentiel_tiennent_dans_le_modele():
    """SBERT ignore sans erreur tout ce qui dépasse 128 tokens : une description trop longue
    doit faire échouer les tests. Seul le tokeniseur est chargé, pas le modèle."""
    transformers = pytest.importorskip("transformers")
    tok = transformers.AutoTokenizer.from_pretrained(f"sentence-transformers/{config.MODEL_NAME}")
    refs = load_reference()
    trop_longues = [(identifiant, n)
                    for table, cle in (("jobs", "job_id"), ("competencies", "competency_id"))
                    for identifiant, texte in zip(refs[table][cle], refs[table]["description"])
                    if (n := len(tok(texte)["input_ids"])) > 128]  # max_seq_length du modèle
    assert not trop_longues, f"descriptions à raccourcir (identifiant, tokens) : {trop_longues}"


def test_tfidf_meme_interface_et_norme_1():
    refs = load_reference()
    corpus = refs["competencies"]["description"].tolist()
    modele = embeddings.TfidfModele(corpus)
    m = embeddings.encode(corpus[:3], modele)
    assert m.shape == (3, modele.get_sentence_embedding_dimension())
    assert np.allclose(np.linalg.norm(m, axis=1), 1)
    assert embeddings.encode([], modele).shape[0] == 0
