# Construction du référentiel de l'application (data/reference/) à partir du ROME
#
# Entrées :
#   - data/interim/rome_jobs.csv et rome_liens.csv   (produits par extraire_rome.py)
#   - data/curation/competences_retenues.csv          (table écrite à la main)
#   - data/curation/descriptions_metiers.csv          (descriptions courtes écrites à la main)
# Sorties : les 4 CSV de data/reference/ (blocks, competencies, jobs, job_competencies)
#
# Lancement depuis la racine du projet : python scripts/construire_referentiel.py

import pandas as pd

DOSSIER_INTERIM = "data/interim"
DOSSIER_REFERENCE = "data/reference"
FICHIER_CURATION = "data/curation/competences_retenues.csv"
FICHIER_DESCRIPTIONS = "data/curation/descriptions_metiers.csv"


# ---------- 1. Les blocs ----------
# Choisis à partir des données (voir notebook 01, partie 4) : en comparant leurs compétences ROME
# (indice de Jaccard + clustering hiérarchique), les 14 métiers se regroupent en 5 familles.
# On y ajoute un bloc pour les compétences transverses (projet, communication).
blocs = pd.DataFrame([
    ("B01", "Analyse & statistiques",
     "Explorer, modéliser et interpréter des données avec des méthodes statistiques pour éclairer une décision."),
    ("B02", "IA & Machine Learning",
     "Concevoir, évaluer, déployer et maintenir des modèles d'apprentissage automatique et des systèmes d'IA."),
    ("B03", "Ingénierie & bases de données",
     "Concevoir, administrer, sécuriser et faire circuler les données dans des bases et des systèmes fiables."),
    ("B04", "BI & aide à la décision",
     "Construire des tableaux de bord, des reportings et des outils décisionnels pour piloter l'activité."),
    ("B05", "Gouvernance & conformité",
     "Encadrer l'usage des données : RGPD, confidentialité, sécurité, stratégie et qualité à l'échelle de l'organisation."),
    ("B06", "Pilotage & communication",
     "Mener un projet, collaborer avec les équipes, comprendre les besoins et présenter des résultats clairement."),
], columns=["block_id", "block_name", "description"])


# ---------- 2. Les compétences ----------
# Le ROME formule une même idée différemment pour chaque métier (ex. « Analyser des données
# pour identifier des tendances » et « Analyser, exploiter, structurer des données »).
# La table de curation regroupe ces formulations en une seule compétence, rangée dans un
# bloc, avec une description de 8 à 20 mots et des mots-clés (outils, synonymes).
curation = pd.read_csv(FICHIER_CURATION, dtype=str, keep_default_na=False)
competences = curation[["competency_id", "label", "description", "block_id", "keywords"]]


# ---------- 3. Les métiers ----------
rome_jobs = pd.read_csv(f"{DOSSIER_INTERIM}/rome_jobs.csv", dtype=str, keep_default_na=False)

# Descriptions courtes : la définition ROME résumée en 2 ou 3 phrases + 1 à 3 autres noms
# du métier (32 à 41 mots). Le modèle SBERT ignore tout ce qui dépasse 128 tokens
# (environ 90 mots) : les définitions ROME complètes (83 à 154 mots) étaient coupées.
courtes = pd.read_csv(FICHIER_DESCRIPTIONS, dtype=str, keep_default_na=False)
description_de = dict(zip(courtes["code_rome"], courtes["description_courte"]))

lignes = []
numero = 1
for _, metier in rome_jobs.iterrows():   # on passe sur chaque métier, une ligne à la fois
    lignes.append({
        "job_id": "J" + str(numero).zfill(2),   # J01, J02, ... J14
        "title": metier["title"],
        "description": description_de[metier["code_rome"]],
        "rome_code": metier["code_rome"],
    })
    numero = numero + 1

metiers = pd.DataFrame(lignes)

# Dictionnaire code ROME -> job_id (ex. "M1419" -> "J01"), utilisé à l'étape 4
code_vers_job = dict(zip(metiers["rome_code"], metiers["job_id"]))


# ---------- 4. Les liens métier -> compétence ----------
# Un métier est lié à une compétence retenue si au moins une des compétences ROME
# regroupées dedans fait partie de sa fiche ROME.
rome_liens = pd.read_csv(f"{DOSSIER_INTERIM}/rome_liens.csv", dtype=str)

# Table « code ROME de la compétence -> compétence retenue »
correspondance = {}
for ligne in curation.itertuples():
    for code in ligne.codes_rome.split(";"):
        correspondance[code] = ligne.competency_id

rome_liens["competency_id"] = rome_liens["code_ogr"].map(correspondance)
rome_liens = rome_liens.dropna(subset=["competency_id"])  # savoirs et compétences écartées

# Une compétence retenue regroupe plusieurs compétences ROME : elle est « au cœur du métier »
# si au moins une d'entre elles est marquée « Principale » pour ce métier (coherence_item).
rome_liens["principale"] = rome_liens["principale"] == "oui"
liens = rome_liens.groupby(["code_rome", "competency_id"], as_index=False)["principale"].any()
liens["job_id"] = liens["code_rome"].map(code_vers_job)

# Importance (de 1 à 3) :
#   3 = au cœur du métier selon le ROME (coeur_metier = « Principale »)
#   1 = compétence transverse (bloc Pilotage & communication) hors cœur de métier
#   2 = tous les autres cas
bloc_de = dict(zip(competences["competency_id"], competences["block_id"]))


def importance(ligne):
    if ligne["principale"]:
        return 3
    if bloc_de[ligne["competency_id"]] == "B06":
        return 1
    return 2


liens["importance"] = liens.apply(importance, axis=1)
liens = liens[["job_id", "competency_id", "importance"]].sort_values(["job_id", "competency_id"])


# ---------- 5. Enregistrement ----------
blocs.to_csv(f"{DOSSIER_REFERENCE}/blocks.csv", index=False)
competences.to_csv(f"{DOSSIER_REFERENCE}/competencies.csv", index=False)
metiers.to_csv(f"{DOSSIER_REFERENCE}/jobs.csv", index=False)
liens.to_csv(f"{DOSSIER_REFERENCE}/job_competencies.csv", index=False)

print(f"{len(blocs)} blocs, {len(competences)} compétences, {len(metiers)} métiers, {len(liens)} liens")
print()
print("Compétences par bloc :")
print(competences["block_id"].map(dict(zip(blocs["block_id"], blocs["block_name"]))).value_counts().to_string())
print()
print("Compétences par métier (et combien d'importance 3) :")
resume = liens.groupby("job_id").agg(competences=("competency_id", "count"),
                                     importance_3=("importance", lambda s: (s == 3).sum()))
resume.index = resume.index.map(dict(zip(metiers["job_id"], metiers["title"])))
print(resume.to_string())