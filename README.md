# Reco métiers · Du récit aux métiers de la donnée

**Projet NLP — ECE ING5 Data & IA, 2026–2027**  
**Équipe — Alix, Pia, Jacky et Harisoa**

## Présentation du projet

Comment explorer les métiers de la donnée à partir d’une expérience racontée avec ses propres mots ? Reco métiers est une application Streamlit qui rapproche un récit des compétences d’un référentiel et propose **jusqu’à trois pistes de métiers**, avec une explication pour chacune.

Une personne peut partir d’un stage, d’un emploi, d’un projet scolaire ou d’une activité associative. L’application montre les passages de son récit qui ont contribué aux recommandations et permet de consulter le détail des scores.

![Accueil de Reco métiers et accès au questionnaire](docs/images/accueil.png)

## Lancer l’application

Depuis la racine du dépôt, dans le dossier qui contient `README.md` et `requirements.txt`, créez et activez un environnement virtuel.

**Sur macOS ou Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Sur Windows avec PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Installez les dépendances et démarrez Streamlit**

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/Accueil.py
```

Ouvrez l’adresse **Local URL** affichée dans le terminal, généralement `http://localhost:8501`. Le premier lancement du moteur peut nécessiter le téléchargement du modèle SBERT. Pour arrêter Streamlit, appuyez sur **Ctrl+C** dans le terminal.

## Parcours dans l’application

### 1. Décrire son expérience

Le questionnaire commence par un récit libre. L’utilisateur peut préciser son parcours, les outils qu’il a utilisés et son autonomie dans les six familles de compétences. Il peut aussi décrire des situations concrètes, comme la protection de données personnelles ou l’évaluation d’un outil d’IA.

Les questions sont définies dans [`data/questionnaire.json`](data/questionnaire.json). Les réponses sont enregistrées dans `data/sessions/` sur la machine qui exécute l’application. Le formulaire invite à éviter les noms, coordonnées et informations confidentielles.

![Niveaux d’autonomie numérotés dans le questionnaire](docs/images/questionnaire.png)

### 2. Lire les recommandations

Chaque carte affiche un métier, son score, sa couverture et son affinité. Un extrait du récit et la compétence associée illustrent le rapprochement. La carte présente aussi les points forts et les compétences à approfondir.

Sur le profil de test **Data Analyst**, construit autour de l’analyse de ventes avec SQL, pandas et un tableau de bord, le métier attendu est apparu en **première position avec un score de 0,57** lors de l’essai documenté. Ce score sert à comparer les pistes proposées pour ce profil.

Si le moteur estime que les éléments fournis sont insuffisants ou que le classement reste sous le seuil de recommandation, l’application invite à compléter le récit. Un export JSON permet de télécharger les métiers et les scores sans inclure le récit saisi.

![Trois pistes de métiers avec leurs scores et leurs justifications](docs/images/resultats.png)

### 3. Comprendre les scores

La page **Transparence** affiche les formules, un exemple chiffré et les rapprochements entre le récit et les compétences. Elle permet de relancer le calcul avec trois réglages :

- **λ**, le poids de l’auto-évaluation dans les scores par famille.
- **κ**, le plancher appliqué aux compétences associées aux outils cochés.
- **Le score minimal de recommandation**, qui détermine si le moteur peut proposer des pistes.

![Formules et exemple chiffré sur la page Transparence](docs/images/transparence.png)

### 4. Explorer le référentiel

Le référentiel rassemble **14 métiers, 70 compétences, 6 familles et 272 liens entre métiers et compétences**. Il a été construit à partir du **ROME 4.0, version 62**, publié par France Travail sous **Licence Ouverte**.

Dans **Métiers**, chaque fiche présente une description et les compétences associées, avec leur importance pour le métier. Dans **Compétences**, la recherche par mot-clé et le filtre par famille permettent d’explorer le catalogue.

![Fiche métier et compétences associées](docs/images/referentiel-metiers.png)

![Recherche de compétences dans le référentiel](docs/images/referentiel-competences.png)

## Comment fonctionne le moteur NLP

1. **Préparer le récit.** `storage.build_answers()` structure les réponses du formulaire. `preprocess.py` extrait des passages des réponses ouvertes et des précisions saisies dans les questions guidées.
2. **Comparer les textes.** `embeddings.py` utilise le modèle SBERT multilingue `paraphrase-multilingual-MiniLM-L12-v2` pour représenter les textes sous forme de vecteurs. La similarité cosinus mesure leur proximité. Le modèle est réutilisé et les embeddings du référentiel sont mis en cache.
3. **Calculer les indicateurs.** `scoring.py` calibre les similarités entre deux seuils. La **couverture** d’un métier est une moyenne pondérée des scores de ses compétences. L’**affinité** mesure la proximité entre le récit complet et la description du métier.
4. **Classer et expliquer.** `recommend.run_engine()` produit le classement et les éléments utiles à l’explication. Streamlit utilise cette sortie pour afficher les cartes et leurs justifications.

Le score de base combine les deux indicateurs :

**Score = α × couverture + (1 − α) × affinité**

Avec un poids de couverture de **0,70**, une couverture de **0,40** et une affinité de **0,60**, le score vaut **0,46**. Ces valeurs servent à illustrer la formule.

## Contributions et étapes d’intégration

| Étape | Responsable | Contribution |
|---|---|---|
| **P1 · Référentiel** | **Alix** | Extraction et sélection des données ROME, regroupement des compétences en six familles, pondération des liens métier–compétence et rédaction de descriptions courtes pour les métiers. |
| **PR 2 et PR 4 · NLP** | **Pia** | Choix et configuration de SBERT, encodage des textes, mise en cache du référentiel et comparaison avec une approche TF-IDF. |
| **PR 7 · Scoring et évaluation** | **Jacky** | Intégration de SBERT au scoring, calibration, constitution des profils de test et étude de l’effet des paramètres sur le classement. |
| **4a · Questionnaire** | **Harisoa** | Alignement des questions sur les six familles du référentiel, ajout des questions sur la classification de textes et le RGPD, et test d’alignement avec les données. |
| **4b · Interface Streamlit** | **Harisoa** | Refonte des pages, affichage des preuves et des scores, gestion du cas sans recommandation, export JSON et exploration du référentiel. |
| **4c · Documentation** | **Harisoa** | Guide de lancement et captures du parcours. |
| **PR 5 · Intégration applicative** | **Harisoa** | Validation du parcours Streamlit avec le moteur SBERT, désactivation du bandeau de démonstration et ajout du test d’intégration. |

## Validation et limites

L’évaluation s’appuie sur **50 paires annotées** pour étudier la calibration et **10 profils de test** avec des résultats attendus. Les profils couvrent des cas typiques, un profil pauvre et deux formulations différentes d’une même expérience. La comparaison entre **TF-IDF et SBERT**, les essais de sensibilité et les ablations sont détaillés dans le [notebook de scoring](notebooks/03_scoring.ipynb).

La dernière exécution de la suite a donné **29 tests réussis**, dont le test qui transforme les réponses du questionnaire, appelle le moteur SBERT et vérifie que des pistes et des preuves sont produites.

```bash
python -m pytest -q
```

Les recommandations se limitent aux métiers du référentiel et dépendent des éléments donnés dans le récit. Un rapprochement de texte peut aussi être discutable. La page Transparence permet d’examiner les valeurs et de comprendre comment elles contribuent au classement.

## Ressources du projet

- [Notebook du référentiel ROME](notebooks/01_referentiel.ipynb)
- [Notebook d’analyse sémantique](notebooks/02_nlp.ipynb)
- [Notebook de scoring et d’évaluation](notebooks/03_scoring.ipynb)
- [Profils de test et métiers attendus](data/test_profiles/attendus.csv)
- [Journal des difficultés et des solutions](docs/journal_difficultes.md)