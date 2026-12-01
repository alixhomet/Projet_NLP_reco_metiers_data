# Note de P2 (Pia) à P3 (Jacky) : brancher les embeddings dans le scoring

Rédigée le 2026-12-01. Liée à la PR n°2 (embeddings SBERT avec cache) et à la PR n°4 (modèle figé dans `config.py`).
Tout ce qui est décrit ici a été **testé hors dépôt** sur une copie de ta branche `scoring/engine` plus mon `embeddings.py`. Les limites de ce test sont en bas.

## Ce que tu as à faire, dans l'ordre

### 1. Récupérer le code de P2
Soit tu attends la fusion de la PR n°2 dans `dev`, soit tu fusionnes ma branche dans la tienne (testé : aucun conflit) :

```bash
git fetch origin
git switch scoring/engine
git merge origin/nlp/embeddings
pip install -r requirements.txt   # ajoute torch et sentence-transformers (téléchargement du modèle au premier lancement)
```

### 2. Modifier `src/scoring.py`
Ton `scoring.py` est aujourd'hui identique à celui de `dev`. Il y a trois modifications.

**a) Import** : ajouter `embeddings`.

```python
from . import config, embeddings, storage
```

**b) Remplacer `_similarities` et `_affinity_raw`.** Elles reçoivent maintenant `ref`, les embeddings du référentiel, au lieu de `comp_ids` et `job_ids`. Les vecteurs sont normalisés : le produit scalaire est directement le cosinus.

```python
def _similarities(segments: list[dict], ref: dict) -> np.ndarray:
    """Matrice (segments x compétences) de cosinus : vecteurs normalisés, produit scalaire."""
    return embeddings.encode([seg["text"] for seg in segments]) @ ref["competencies"].T


def _affinity_raw(text: str, ref: dict) -> np.ndarray:
    """Similarité brute entre tout le texte du profil et chaque métier."""
    if not text:
        return np.zeros(ref["jobs"].shape[0])
    return (embeddings.encode([text]) @ ref["jobs"].T)[0]
```

**c) Dans `compute_scores`** : calculer `ref` une fois, juste après `comp_ids`, et le passer aux deux fonctions.

```python
comp_ids = list(comps["competency_id"])
ref = embeddings.encode_reference(refs)           # (70, 384) et (14, 384), lus dans .cache/ si déjà calculés
...
sim_matrix = _similarities(segments, ref)          # était : _similarities(segments, comp_ids)
...
affinity = calibrate(_affinity_raw(text, ref), p["tau_low"], p["tau_high"])   # était : (text, job_ids)
```

Les lignes de `ref["competencies"]` et `ref["jobs"]` suivent l'ordre de `competencies.csv` et `jobs.csv`, donc celui de `comp_ids` et `job_ids`. Rien d'autre à changer : `recommend.py` et l'application appellent déjà `run_engine(answers, refs, params)` sans modèle.

### 3. Lancer les tests
```bash
pytest
```
Compte environ 20 à 30 s : les tests du moteur chargent maintenant le vrai modèle. Si c'est trop lent pour toi, dis-le-moi, on peut passer un faux modèle dans les tests.

### 4. Passer les scores en réel
- Passer `PHASE1_FAKE_SCORES` à `False` dans `src/config.py` : **PR dédiée**, annoncée aux quatre (`config.py` est commun). Le bandeau « scores factices » disparaît de l'application.
- Ensuite : calibrer τ_bas, τ_haut, puis α, κ, λ et le seuil du garde-fou avec tes paires annotées.

### 5. Ouvrir ta PR
Elle n'est pas encore ouverte. La n°3 est déjà prise (application) : ce sera le numéro suivant. Sans elle, personne ne peut relire ton travail, et mon notebook 02 (sections 7 à 9) lit ton fichier `data/test_profiles/paires_annotees.csv`.

## Ce que j'ai vérifié (copie de ta branche + `embeddings.py`)
- La fusion de `nlp/embeddings` dans `scoring/engine` se fait sans conflit.
- Avec le patch ci-dessus : 26 tests verts, et le profil vide déclenche toujours le garde-fou.
- `encode_reference` renvoie `(70, 384)` et `(14, 384)`, vecteurs de norme 1.
- Temps mesurés sur mon poste : premier appel de `run_engine` environ 17 s (chargement du modèle), les suivants 0,16 s. Le modèle n'est chargé qu'une fois par processus (`get_model` est mémorisé).
- Tes 50 paires : les identifiants de compétences existent tous dans le référentiel.
- Ton profil `profil_01_data_scientist.json` respecte le contrat des réponses. Il donne : Ingénieur statisticien 0,58, Data Scientist 0,50, Data Analyst 0,49. **Non calibré, à titre indicatif** : les seuils par défaut sont ceux de départ.
- Le notebook 02 s'exécute sans erreur avec ton fichier de paires (10 cellules de code).

## Ce que je n'ai pas vérifié
- Ton notebook 03.
- Les tests sur un autre poste que le mien (temps de téléchargement du modèle au premier lancement).
- Un profil long : le modèle **ignore tout ce qui dépasse 128 tokens** (environ 90 mots). Ton profil de test fait 91 tokens pour 4 segments. Un vrai profil avec trois réponses ouvertes détaillées peut dépasser la limite pour l'**affinité globale**, qui encode le texte complet. À voir : découper le texte, ou faire la moyenne des similarités par segment.

## Points à connaître avant de calibrer
- **Seuils** : sur tes 50 paires, le 90e percentile des « non » est à 0,50 et la médiane des « oui » à 0,55. τ_bas et τ_haut seraient donc très proches, et les valeurs par défaut (0,25 et 0,75) semblent trop écartées. Indicatif seulement : 50 paires, un annotateur, 25 compétences sur 70.
- **Négation** : le modèle comprend mal « sans… ».
- **Décision D8** (à trancher avec moi) : encoder une compétence avec sa description seule (choix actuel, AUC 0,89) ou avec libellé, description et mots-clés (AUC 0,87 mais meilleur « première compétence trouvée », 72 % contre 60 %). Changer ce choix change les embeddings, donc la calibration : mieux vaut décider avant de calibrer.
- **Descriptions de métiers** : 13 sur 14 dépassent 128 tokens, la fin est ignorée pour l'affinité. P1 doit les ramener à 2 ou 3 phrases (prévu jeudi). Le cache se recalcule tout seul quand les CSV changent, mais **calibre après leurs corrections**, sinon la calibration est à refaire.
- **Cache** : `.cache/` est ignoré par Git. Changer de modèle, un CSV ou le texte encodé recalcule tout, sans jamais servir un cache périmé.

## Contact
Pia (P2). Détails et résultats : description de la PR n°2 et `notebooks/02_nlp.ipynb`.
