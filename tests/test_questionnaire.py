import csv
from collections import Counter

from src import config, storage


def test_questionnaire_aligne_sur_le_referentiel():
    questionnaire = storage.load_questionnaire()
    sections = {
        section["id"]: section["questions"]
        for section in questionnaire["sections"]
    }
    reference = config.QUESTIONNAIRE_PATH.parent / "reference"

    with (reference / "blocks.csv").open(encoding="utf-8", newline="") as fichier:
        blocs = {ligne["block_id"] for ligne in csv.DictReader(fichier)}

    assert Counter(q["block"] for q in sections["likert"]) == Counter(blocs)

    questions_guidees = {q["id"]: q["block"] for q in sections["guided"]}
    assert questions_guidees["rgpd"] == "B05"
    assert questions_guidees["classification_textes"] == "B02"
    assert "tokenisation" not in questions_guidees

    with (reference / "competencies.csv").open(encoding="utf-8", newline="") as fichier:
        mots_cles = {
            mot.strip()
            for ligne in csv.DictReader(fichier)
            for mot in ligne["keywords"].split(";")
        }

    outils = next(q["options"] for q in sections["tools"] if q["id"] == "outils")
    assert outils
    assert "spaCy" not in outils
    assert set(outils) <= mots_cles