# Reco métiers · Du récit aux métiers de la donnée

**Projet NLP — ECE ING5 Data & IA, 2026–2027 · Groupe 2**

**Alix Monouryhomet, Pia Ayrivié, Jacky Siewe et Harisoa Randrianasolo**

## Le projet

Comment proposer des métiers à partir d’une expérience racontée avec ses propres mots ? **Reco métiers** analyse un récit, rapproche ses passages des compétences d’un référentiel et propose jusqu’à **trois métiers de la donnée**. Chaque piste est accompagnée d’un score et d’un extrait du récit qui illustre l’un des rapprochements effectués par le moteur.

L’application s’appuie sur un référentiel construit à partir du ROME et sur un moteur qui combine **analyse sémantique**, **couverture des compétences** et **affinité avec le métier**.

![Accueil de Reco métiers et accès au questionnaire](docs/images/accueil.png)

## Lancer l’application

Depuis la racine du dépôt, créez un environnement virtuel et activez-le.

**macOS ou Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Installez les dépendances, puis démarrez Streamlit.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/Accueil.py
```

Ouvrez l’adresse **Local URL** affichée dans le terminal, généralement [http://localhost:8501](http://localhost:8501). Le premier calcul peut nécessiter le téléchargement du modèle SBERT. Pour arrêter l’application, utilisez **Ctrl+C**.

## Démarche du projet

Le travail a suivi quatre étapes. Le référentiel définit ce que le système peut recommander. Le NLP mesure la proximité des textes. Le scoring transforme ces mesures en pistes de métiers. Streamlit permet de les consulter et de comprendre le calcul.

| Étape | Responsable | Choix principal |
|---|---|---|
| **Référentiel** | Alix Monouryhomet | Sélectionner les métiers de la donnée dans le ROME, regrouper les formulations proches et pondérer les compétences selon leur place dans chaque métier. |
| **Analyse sémantique** | Pia Ayrivié | Comparer une approche lexicale TF-IDF à un encodeur SBERT multilingue et mettre en cache les embeddings du référentiel. |
| **Scoring et évaluation** | Jacky Siewe | Calibrer les similarités, combiner couverture et affinité, puis évaluer le classement et l’abstention sur des profils de test. |
| **Application et intégration** | Harisoa Randrianasolo | Construire le questionnaire, afficher les recommandations et les graphiques, puis vérifier le parcours avec le moteur SBERT. |

### 1. Construire le référentiel

Le référentiel est issu du **ROME 4.0, version 62**, publié par France Travail sous **Licence Ouverte**. Il rassemble **14 métiers, 70 compétences, 6 familles et 272 liens entre métiers et compétences**.

La sélection des métiers délimite le périmètre de l’application. Le regroupement des savoir-faire en compétences communes permet de comparer les métiers sur une base partagée. Chaque lien reçoit un poids de **1 à 3**. Les compétences au cœur du métier ont ainsi davantage d’influence sur son score de couverture. Les descriptions courtes des métiers facilitent leur encodage par SBERT.

La construction du référentiel est documentée dans le [notebook ROME](notebooks/01_referentiel.ipynb).

### 2. Mesurer la proximité entre le récit et les compétences

`storage.build_answers()` structure les réponses du formulaire. `preprocess.py` extrait des passages du récit et des précisions saisies dans les questions guidées. Ce découpage permet de retrouver le passage qui a produit le rapprochement le plus élevé pour une compétence donnée.

`embeddings.py` utilise **SBERT multilingue** (`paraphrase-multilingual-MiniLM-L12-v2`) pour représenter les passages et les descriptions de compétences par des vecteurs. Le moteur mesure leur proximité avec la **similarité cosinus**. Le modèle est réutilisé et les vecteurs du référentiel sont mis en cache.

**TF-IDF** sert de point de comparaison. Cette approche pondère les mots présents dans les textes. SBERT représente les passages dans leur contexte, ce qui permet aussi d’étudier les rapprochements entre formulations différentes. La méthode et la comparaison sont présentées dans le [notebook d’analyse sémantique](notebooks/02_nlp.ipynb).

### 3. Transformer les similarités en scores de métiers

Dans `scoring.py`, le moteur retient, pour chaque compétence, la similarité la plus élevée parmi les passages du récit. Il la **recalibre entre deux seuils** pour obtenir une valeur de 0 à 1. La sélection d’un outil peut ensuite appliquer un plancher **κ** aux compétences associées à cet outil.

Le score d’un métier combine deux indicateurs.

| Indicateur | Calcul |
|---|---|
| **Couverture** | Moyenne des valeurs obtenues pour les compétences du métier, pondérée par leur importance. |
| **Affinité** | Proximité sémantique recalibrée entre le texte du profil et la description du métier. |

**Score = α × couverture + (1 − α) × affinité**

Par exemple, avec **α = 0,70**, une couverture de **0,40** et une affinité de **0,60** donnent `0,70 × 0,40 + 0,30 × 0,60 = 0,46`.

L’**auto-évaluation** intervient dans le diagnostic par famille via le paramètre **λ**. `recommend.run_engine()` produit le classement et les extraits associés aux compétences. Un **garde-fou** permet au moteur de s’abstenir lorsque les rapprochements ou les scores sont trop faibles.

## Parcours dans l’application

### 1. Décrire son expérience

L’utilisateur saisit un récit libre, puis peut compléter son parcours, les outils utilisés, son niveau d’autonomie et les situations qu’il a rencontrées. Les questions sont définies dans [`data/questionnaire.json`](data/questionnaire.json). Les réponses restent accessibles pendant la navigation dans la session, jusqu’à la création d’un nouveau questionnaire.

Lorsque l’analyse est lancée, les réponses sont enregistrées dans `data/sessions/` sur la machine qui exécute l’application. Le formulaire invite à éviter les noms, coordonnées et informations confidentielles.

![Questionnaire et saisie du récit d’expérience](docs/images/questionnaire.png)

### 2. Lire les recommandations et comparer les familles

Chaque carte présente le **score**, la **couverture**, l’**affinité** et un extrait du récit associé à une compétence. Elle indique aussi les points forts et les compétences à approfondir. L’export JSON contient les métiers et les scores affichés. Le récit saisi reste hors de l’export.

Sur l’exemple illustré ci-dessous, le profil décrit une analyse de ventes avec SQL, pandas et un tableau de bord. **Data Analyst**, le métier attendu, apparaît en **première position avec un score de 0,56 sur 1**. Le score sert à comparer les pistes proposées pour ce profil.

![Trois pistes de métiers avec leurs scores et leurs justifications](docs/images/resultats.png)

Le graphique compare les **six familles sur une même échelle de 0 à 1**. Il donne une vue d’ensemble du profil. Les cartes de métiers présentent, elles, la couverture et l’affinité propres à chaque piste.

![Graphique en barres des scores par famille de compétences](docs/images/resultats-scores-par-famille.png)

### 3. Suivre le calcul dans Transparence

La page **Transparence** affiche les formules, un exemple chiffré et les scores obtenus. Elle permet de modifier **λ**, **κ** et le **seuil minimal de recommandation**, puis de recalculer les résultats à partir du même questionnaire.

![Détail des rapprochements et des scores sur la page Transparence](docs/images/transparence.png)

La **carte de similarité** affiche le cosinus brut **avant recalibrage**. Chaque ligne représente un passage du récit (`P1`, `P2`…), et chaque colonne une compétence. La vue se limite aux trois compétences dont les meilleures similarités sont les plus élevées. Elle permet de repérer quel passage a contribué à un rapprochement et de comparer sa valeur brute à la valeur recalibrée affichée sur la page.

![Carte de similarité cosinus entre les passages du récit et les compétences](docs/images/transparence-similarites.png)

#### Quand aucune piste n’atteint le seuil

Pour vérifier l’abstention dans l’interface, nous avons relevé le seuil minimal à **1,00** sur le profil de démonstration. Les recommandations disparaissent, les scores par famille restent visibles et l’application propose de compléter le récit.

![Écran de résultats sans recommandation, avec les scores par famille](docs/images/resultats-sans-recommandation.png)

### 4. Explorer le référentiel

L’onglet **Métiers** présente les fiches et les compétences associées, avec leur importance. L’onglet **Compétences** permet de faire une recherche par mot-clé ou de filtrer par famille.

![Fiche métier et compétences associées](docs/images/referentiel-metiers.png)

![Onglet Compétences et filtres du référentiel](docs/images/referentiel-competences.png)

## Évaluation et limites

L’évaluation est menée à deux niveaux. Le premier vérifie la capacité du modèle à rapprocher une phrase d’une compétence pertinente. Le second examine si le métier attendu apparaît dans les recommandations.

| Évaluation | TF-IDF | SBERT |
|---|---:|---:|
| **AUC ROC sur 50 paires phrase–compétence annotées** | 0,69 | 0,89 |
| **Métier attendu en première position sur 9 profils documentés** | 3/9 | 5/9 |
| **Métier attendu parmi les 3 premières pistes sur ces profils** | 7/9 | 9/9 |

L’**AUC ROC** mesure la capacité à classer les paires pertinentes devant les paires non pertinentes. Le **Top 3** évalue le classement des métiers dans la configuration expérimentale décrite dans le notebook. Un **dixième profil**, pauvre en informations, a servi à vérifier que le moteur pouvait s’abstenir.

L’analyse par retrait de composants montre le rôle de l’affinité. Sur les mêmes profils, le nombre de métiers attendus retrouvés dans le Top 3 passe de **9/9 à 6/9** lorsque l’affinité est retirée.

Ces résultats sont **exploratoires**. Les profils ont aussi servi à étudier les réglages. Une évaluation sur des profils indépendants permettrait d’estimer la capacité du système à bien classer de nouveaux récits. Des rapprochements restent discutables. Dans la démonstration, un passage sur l’exploration de données est associé à **« Exploitation de solutions d’IA »** alors que le passage ne décrit pas explicitement cet usage. L’affichage de l’extrait permet de repérer et d’examiner cette erreur.

Le protocole, les réglages et les résultats détaillés sont disponibles dans le [notebook de scoring et d’évaluation](notebooks/03_scoring.ipynb).

## Vérifier l’intégration

Lors de la validation de l’intégration SBERT, **29 tests ont réussi**, dont un test qui transforme les réponses du questionnaire, appelle le moteur et vérifie que des pistes accompagnées de preuves textuelles sont produites.

```bash
python -m pytest -q
```

Les [profils de test et métiers attendus](data/test_profiles/attendus.csv) permettent de retrouver les cas d’évaluation. Le [journal des difficultés](docs/journal_difficultes.md) retrace les problèmes rencontrés et les solutions retenues.