# Avancement du projet

Fichier de suivi commun : mettez-le à jour dans la PR de votre tâche (cochez, ajoutez une ligne datée dans l'historique). Les difficultés vont dans `journal_difficultes.md`.

**État au 2026-11-18 : phase 1 terminée.** L'application tourne de bout en bout (questionnaire, résultats, transparence, référentiel) avec le mini-référentiel d'exemple et des **similarités factices**. Le classement affiché n'a aucune valeur réelle (bandeau orange dans l'app, drapeau `PHASE1_FAKE_SCORES` dans `src/config.py`).

**2026-11-29 : référentiel réel livré par P1 et fusionné dans `dev`.** `data/reference/` contient le référentiel construit à partir du ROME 4.0 : 6 blocs, 70 compétences, 14 métiers, 272 liens, avec une importance tirée du cœur de métier ROME. `pytest` vert (15 tests) et l'appli tourne. Les similarités restent factices tant que P2 et P3 n'ont pas branché SBERT.

**2026-12-01 : embeddings SBERT livrés en PR, application avancée.**
- P2 : PR n°2 (embeddings, cache, baseline TF-IDF, notebook 02) en relecture par Alix et Jacky, PR n°4 (modèle figé dans `config.py`) ouverte. `get_model` est mémorisé pour que le moteur n'ait pas à passer de modèle.
- P4 : PR n°3, n°5 et n°6 fusionnées dans `dev` (questionnaire aligné sur ROME, pages et interface finalisées). Les cinq pages se parcourent sans erreur en partant de `Accueil.py` (test hors dépôt avec `streamlit.testing`).
- Vérifié hors dépôt sur `dev` + PR n°2 : 27 tests verts, et le vrai cosinus branché à la place des deux fonctions factices passe dans `run_engine` sans autre modification (premier appel environ 3 s, les suivants 0,1 s). Le classement est cohérent sur deux profils courts, à titre indicatif seulement.
- `dev` n'a pas encore `embeddings.py` ni de scoring réel : **les similarités restent factices** et `PHASE1_FAKE_SCORES` vaut toujours `True`.
- Ordre restant : fusion de la PR n°2, branchement par P3, puis corrections de P1 sur les descriptions de métiers (128 tokens) **avant** la calibration de P3.
- Relecteurs assignés sur GitHub le 1er déc : Alix et Jacky sur les PR n°2 et n°4. Marche à suivre testée pour que P3 branche le cosinus : `docs/transmission_P2_vers_P3.md`.
- **Oral : mardi 8 décembre, 10 à 15 min de présentation** (dit par Pia le 1er déc). Heure, TP3 inclus ou non, et date limite du dépôt Boostcamp restent à confirmer. Il n'y a plus de jour de marge : à discuter, avancer le gel du code au samedi 5 au soir.

## Ce qui a été fait (phase 1, squelette)

- Arborescence conforme à la conception, `.gitignore`, `.gitattributes` (nbstripout), `.streamlit/config.toml`, `pytest.ini`, `requirements.txt` épinglé (Python 3.14.3).
- Référentiel d'exemple dans `data/reference/` : 6 blocs, 30 compétences, 6 métiers, 65 liens métier-compétence. Chaque description commence par `EXEMPLE`.
- `data/questionnaire.json` : 6 sections, 3 questions ouvertes, 3 questions guidées, 6 items Likert (un par bloc). Toutes les questions sont marquées `EXEMPLE`.
- `src/` : un module par ligne du tableau de la conception, avec docstrings et commentaires.
  - Réel : chargement et validation du référentiel, segmentation en phrases, stockage des sessions, calibration `s'(c)`, plancher κ des outils cochés, score de bloc avec Likert (λ), couverture par métier, couverture globale (moyenne pondérée des blocs), départage à 0.02 près, lacunes, preuves, garde-fou, explications par gabarit, graphiques Plotly.
  - Factice : les similarités segment-compétence et texte-métier (`scoring._similarities` et `scoring._affinity_raw`, hash déterministe).
  - Squelette : `embeddings.py` (seul `reference_hash` est réel).
- Application Streamlit : `Accueil` et 4 pages. Questionnaire généré depuis le JSON, sauvegarde en `data/sessions/`, résultats (top 3, radar, barres, valeurs en texte), transparence (carte de similarité, paramètres τ_bas, τ_haut, α), référentiel.
- `tests/` : 14 tests `pytest` (identifiants, clés étrangères, volumes, bornes [0, 1], forme du contrat, déterminisme, garde-fou).
- Vérification : `pytest` vert, parcours complet testé dans un navigateur sans erreur console.
- Branches créées : `main`, `dev`, `data/referentiel`, `nlp/embeddings`, `scoring/engine`, `app/streamlit`.

## Ce qu'il reste à faire

### P1 Données (`data/referentiel`)

- [x] ROME 4.0 version 62 (publiée le 19/10/2026) téléchargé sur data.gouv.fr le 22/11/2026, rangé dans `data/raw/` (ignoré par Git, 38 Mo). Licence Ouverte (à citer dans le notebook).
- [x] Exploration du ROME (29 fichiers, choix justifié des 14 métiers) dans le notebook 01.
- [x] Extraction des 14 métiers data par `scripts/extraire_rome.py` vers `data/interim/` : `rome_jobs.csv` (14 métiers, avec leurs appellations), `rome_competences.csv` (327 compétences), `rome_savoirs.csv` (149 savoirs, diplômes retirés), `rome_liens.csv` (695 liens, avec le cœur de métier ROME).
- [x] Référentiel dans `data/reference/`, construit par `scripts/construire_referentiel.py` :
  - 6 blocs choisis à partir des données (regroupement des 14 métiers selon leurs compétences ROME, plus un bloc transverse) : B01 Analyse & statistiques, B02 IA & Machine Learning, B03 Ingénierie & bases de données, B04 BI & aide à la décision, B05 Gouvernance & conformité, B06 Pilotage & communication.
  - 70 compétences : les 319 savoir-faire ROME regroupés par sens et reformulés (descriptions de 8 à 20 mots, mots-clés pour les cases à cocher). Correspondance traçable dans `data/curation/competences_retenues.csv` (colonne `codes_rome`). 4 compétences trop vagues écartées. Curation relue.
  - 14 métiers (`J01` à `J14`) avec leur définition ROME, enrichie de leurs appellations (« Aussi appelé : … »), et leur `rome_code`.
  - 272 liens métier-compétence. Importance : 3 = cœur de métier selon le ROME (`coherence_item`, « Principale »), 1 = compétence transverse (B06) hors cœur, 2 = autres.
- [x] Tests adaptés (`tests/test_reference.py`) : volumes du vrai référentiel, chaque bloc et chaque métier utilisé, plus de mention `EXEMPLE`.
- [x] `notebooks/01_referentiel.ipynb` complet et commenté (exploration, extraction, blocs par clustering, curation, référentiel, validation TF-IDF + KMeans, limites).
- [x] `scikit-learn` ajouté à `requirements.txt` (clustering et TF-IDF du notebook 01).
- [ ] 11 à 28 compétences par métier, au-dessus de la cible de 8 à 15 de la conception : à réduire seulement si P3 voit un problème au scoring.
- [ ] Proposer des colonnes secteur / type de poste si l'équipe les retient (décision 3). Source trouvée pendant l'exploration : `arborescence_secteur_activite` du ROME (35 secteurs, un secteur principal par métier), plutôt que la NAF. Autre piste : les centres d'intérêt (`arborescence_centre_interet`).
- [ ] Slides de la partie données.

### P2 NLP (`nlp/embeddings`)
- [x] `paraphrase-multilingual-MiniLM-L12-v2` vérifié et testé sur les 50 paires annotées de P3 (indicatif). torch 2.15 / sentence-transformers 6.3 fonctionnent sur Python 3.14.
- [ ] Figer le modèle dans `config.py` : PR dédiée annoncée aux quatre (commit prêt en local, PR non ouverte). Aucun autre modèle SBERT n'a été comparé.
- [x] `get_model`, `encode`, `encode_reference` (cache `.npy` dans `.cache/`, invalidé par le hash des CSV et des textes encodés). Mode d'emploi pour P3 et P4 dans la docstring de `src/embeddings.py`. `get_model` est mémorisé (`lru_cache`) : le moteur appelle `encode` sans modèle sans recharger SBERT.
- [x] Baseline TF-IDF (`TfidfModele`). fastText non fait.
- [x] `notebooks/02_nlp.ipynb` et dépendances dans `requirements.txt` (PR n°2, en attente de relecture).
- [ ] Trancher avec P3 « description seule » ou « libellé + description + mots-clés » pour encoder une compétence (décision D8 du todo).
- [x] Note de transmission à P3 : `docs/transmission_P2_vers_P3.md` (code testé sur une copie de `scoring/engine`).
- [ ] Exécuter `notebooks/02_nlp.ipynb` de haut en bas dans VS Code (noyau `.venv`) avec les paires de P3 : récupérer ses fichiers par `git checkout origin/scoring/engine -- data/test_profiles` sans les commiter. À refaire sur ses 10 profils de test quand ils existent.
- [ ] Slides « analyse sémantique », explication du TP3, journal des difficultés (échéance dim 6 déc).

### P3 Scoring (`scoring/engine`)
- [ ] Remplacer `_similarities` et `_affinity_raw` par le cosinus sur les embeddings de P2, puis passer `PHASE1_FAKE_SCORES` à `False` (PR sur `config.py`).
- [ ] Écrire 8 à 10 profils de test dans `data/test_profiles/` (même format que les sessions), à partir des 14 métiers de `data/reference/jobs.csv` (décision 9).
- [ ] Calibrer τ_bas, τ_haut (paires annotées), α, κ, λ, seuil du garde-fou.
- [ ] Évaluation : top-1 / top-3, TF-IDF contre SBERT, paraphrases, ablations, sensibilité, profil pauvre. `notebooks/03_scoring.ipynb` et `04_evaluation.ipynb`.
- [ ] Implémenter `pref_bonus` une fois le critère décidé.

### P4 Application (`app/streamlit`)
- [ ] Adapter `data/questionnaire.json` aux 6 nouveaux blocs : les items Likert pointent encore sur les anciens (`nlp` → B03, `python` → B04, `gestion_projet` → B05, `cloud` → B06), ce qui ne plante pas mais donne un sens faux. Revoir aussi les questions guidées (`tokenisation` → B03) et les outils à cocher (mots-clés disponibles dans `competencies.csv`).
- [ ] Brancher le moteur réel (modèle en `st.cache_resource`, embeddings en `st.cache_data`).
- [ ] Finaliser les questions avec l'équipe, polir les pages Résultats et Transparence.
- [ ] Gestion du repo : protéger `main`, fusions dans `dev`, `main` à jour.
- [ ] Démo, répétition, dépôt Boostcamp, slides de la partie application.

### Tous
- [ ] Journal des difficultés au fil de l'eau (`journal_difficultes.md`).
- [ ] Notebooks commentés à chaque étape, slides de sa partie, présentation orale individuelle.
- [x] Date de l'oral : mardi 8 décembre, 10 à 15 min de présentation (Pia, 2026-12-01).
- [ ] Confirmer l'heure, si le TP3 (5 min) est inclus dans la présentation, et la date limite du dépôt Boostcamp ; ajuster les phases.

## Décisions à prendre à quatre

1. **Langue du questionnaire** et liste des 15 à 20 métiers.
2. **Relecteur des PR** de chaque module.
3. **Préférences de poste** : `jobs.csv` n'a ni secteur ni type de poste. Quel critère de correspondance pour `pref_bonus` ? Le bonus est-il inclus dans `score` ? (aujourd'hui : exclu du `score`, ajouté pour le classement, valeur 0.0)
4. **Garde-fou** : le contrat de sortie n'a pas de champ « insuffisant ». Aujourd'hui `job_ranking` est vide et `profile_summary` porte le message. Ajouter un champ (PR dédiée) ou garder ainsi ?
5. **Likert** : 6 items, un par bloc, dont `cloud` (l'exemple du contrat n'en avait que 5).
6. **Fichiers hors structure** ajoutés pour que tout tourne : `app/ui.py`, `pytest.ini`, `.gitattributes`, `src/__init__.py`. À garder ?
7. **Questionnaire** : widgets libres plutôt que `st.form` (progression en direct, précision affichée seulement si « oui »).
8. **Métiers hors ROME** : le ROME 4.0 (v62) ne contient ni Ingénieur NLP ni Ingénieur MLOps (ils sont fondus dans M1889 « Ingénieur IA »). Les ajouter à la main (description + compétences, documentés dans le notebook 01) ou s'en tenir aux 14 métiers ROME ? Conséquence : sans eux, les blocs « NLP » et « Cloud & MLOps » ne mènent à aucun métier et doivent être remplacés par des blocs adaptés aux 14 métiers (BI, bases de données, gouvernance…), ce qui change aussi les items Likert (décision 5).
9. **Liste des 14 métiers ROME retenus** (voir `data/reference/jobs.csv`) : Data Analyst, Data Scientist, Data Engineer, Ingénieur IA / Machine Learning, Spécialiste IA embarquée, Ingénieur statisticien, Biostatisticien, Développeur BI, Analyste BI, Consultant BI, Architecte bases de données, Administrateur bases de données, Chief Data Officer, DPO. À valider avant que P3 écrive les profils de test.
10. **Blocs** : les 6 blocs d'exemple (Data Analysis, ML, NLP, Programmation, Gestion de projet, Cloud & MLOps) sont remplacés par 6 blocs issus des données ROME (voir P1). Programmation et cloud ne sont plus des blocs : les outils (Python, SQL, Docker…) sont des mots-clés des compétences. Si l'équipe ajoute Ingénieur NLP ou MLOps (décision 8), un bloc NLP pourra être ajouté.

## Lancer et tester

```bash
pip install -r requirements.txt
nbstripout --install        # une fois par clone
streamlit run app/Accueil.py
pytest
```

Extraction ROME (P1, nécessite le ZIP du ROME dézippé dans `data/raw/`) :

```bash
python scripts/extraire_rome.py            # ROME brut -> data/interim/
python scripts/construire_referentiel.py   # data/interim/ + curation -> data/reference/
```

## Historique

| Date | Changement | Auteur |
| --- | --- | --- |
| 2026-11-17 | Squelette phase 1 (voir ci-dessus) | P4 avec Claude |
| 2026-11-18 | `Conception.md` renommé en `conception.md` | P4 avec Claude |
| 2026-11-22 | Extraction des 14 métiers data du ROME 4.0 v62 (`scripts/extraire_rome.py`, `data/interim/`), décisions 8 et 9 ajoutées | P1 |
| 2026-11-22 | Référentiel réel dans `data/reference/` (6 blocs, 70 compétences, 14 métiers, 272 liens) via `scripts/construire_referentiel.py` et `data/curation/`, tests adaptés, décision 10 ajoutée | P1 |
| 2026-11-29 | Exploration du ROME, importance tirée du cœur de métier ROME, appellations dans les descriptions, notebook 01 complet, scikit-learn ajouté | P1 |
| 2026-12-01 | Embeddings SBERT avec cache, baseline TF-IDF, notebook 02, 26 tests verts sur la branche (PR n°2, en relecture par Alix et Jacky) | P2 |
| 2026-12-01 | `get_model` mémorisé (le moteur ne rechargeait pas SBERT à chaque appel), test ajouté. PR n°4 : modèle figé dans `config.py` | P2 |
| 2026-12-01 | Questionnaire aligné sur ROME (PR n°3, n°5), pages et interface finalisées (PR n°6), fusionnées dans `dev` | P4 |
| 2026-12-01 | Note de P2 à P3 pour brancher le cosinus, relecteurs Alix et Jacky assignés sur les PR n°2 et n°4, oral fixé au mardi 8 décembre | P2 |
