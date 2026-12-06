"""Vérifie que les réponses du questionnaire alimentent le moteur SBERT."""

from src import config, data_loader, recommend, storage


def test_questionnaire_alimente_le_moteur_reel():
    # On reprend le profil Data Analyst utilisé pour l’essai dans Streamlit.
    questionnaire = storage.load_questionnaire()
    profil = storage.load_session(
        config.QUESTIONNAIRE_PATH.parent
        / "test_profiles"
        / "profil_02_data_analyst.json"
    )

    # On met les réponses au format du formulaire, par exemple « likert.stats ».
    valeurs = {}
    for section in questionnaire["sections"]:
        section_id = section["id"]
        for question in section["questions"]:
            question_id = question["id"]
            cle = f"{section_id}.{question_id}"

            if section_id == "tools":
                valeurs[cle] = profil["tools"]
                continue

            reponse = profil.get(section_id, {}).get(question_id)
            if question["type"] == "yes_no_detail" and reponse:
                # Le formulaire sépare le oui/non du détail écrit.
                valeurs[cle] = reponse["reponse"]
                valeurs[f"{cle}.detail"] = reponse["detail"]
            elif reponse is not None:
                valeurs[cle] = reponse

    # Comme dans Streamlit, on prépare les réponses avant de lancer le moteur.
    reponses = storage.build_answers(questionnaire, valeurs)
    resultats = recommend.run_engine(reponses, data_loader.load_reference())

    # Le bandeau doit être désactivé et le moteur doit fournir de quoi
    # afficher les pistes avec au moins une justification.
    assert not config.PHASE1_FAKE_SCORES
    assert resultats["similarity_matrix"]["rows"]
    assert resultats["job_ranking"], "Le profil Data Analyst doit produire des pistes."
    assert any(piste["evidence"] for piste in resultats["job_ranking"])