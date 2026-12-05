"""Tests de la segmentation : cas limites des textes libres."""
from src.preprocess import extract_segments, split_sentences


def test_texte_vide():
    assert split_sentences("") == []
    assert extract_segments({"open": {"q": ""}}) == []


def test_texte_tres_court_est_ignore():
    assert split_sentences("ok") == []  # moins de 3 caractères : pas un segment


def test_texte_sans_point_reste_un_segment():
    assert split_sentences("j'ai fait du python et du sql au travail") == [
        "j'ai fait du python et du sql au travail"]


def test_deux_phrases_et_retour_a_la_ligne():
    assert split_sentences("J'ai codé. Puis testé !\nEnfin livré") == [
        "J'ai codé.", "Puis testé !", "Enfin livré"]
