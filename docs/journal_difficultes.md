# Journal des difficultés

Chacun consigne ici, au fil de l'eau, ses difficultés et leur résolution (une ligne par difficulté). Le sujet demande de les présenter à l'oral.

| Date | Problème | Solution | Auteur |
| --- | --- | --- | --- |
| 2026-11-22 | Le ROME formule chaque compétence différemment selon le métier : 76 % des 319 savoir-faire ne sont utilisés que par un seul métier, et deux métiers partagent en moyenne 3 % de leurs compétences. Impossible de comparer les métiers ou de construire des blocs avec ces compétences brutes | Regroupement des 319 savoir-faire en 70 compétences par sens (curation), avec la trace des codes d'origine (`codes_rome`). Le recouvrement moyen entre métiers passe de 0,03 à 0,20 | P1 |
| 2026-11-28 | L'importance des compétences avait d'abord été fixée par une règle « blocs cœur » choisie par l'équipe ; l'exploration a révélé que le ROME marque les compétences centrales de chaque métier (`coherence_item`, `coeur_metier = Principale`) | Importance 3 tirée du ROME, plus fidèle à la source officielle ; seule la distinction 1 / 2 reste une règle de l'équipe | P1 |
| 2026-11-28 | Le fichier ROME `unix_arborescence_secteur_naf_v462_utf8.csv` est encodé en Latin-1 alors que son nom indique UTF-8 : `pd.read_csv` plante (`UnicodeDecodeError`) | Lecture dans un `try` / `except`, avec relecture en `encoding="latin-1"`. Fichier finalement non utilisé | P1 |
| 2026-12-01 | Crainte que `torch` et `sentence-transformers` ne s'installent pas sur Python 3.14 (point bloquant du planning) | Test dans un venv propre : installation sans erreur (sentence-transformers 6.3.0, torch 2.15.0 CPU), le modèle se charge et encode. Pas besoin de passer en 3.12 | P2 |
| 2026-12-01 | Le modèle tronque les textes à 128 tokens : 13 descriptions de métiers sur 14 dépassent (121 à 242 tokens, médiane 163), donc la fin de la description n'est pas lue pour l'affinité globale | À transmettre à P1 (cité dans la PR n°2) : ramener les descriptions à 2 ou 3 phrases (règle de la conception). Les 70 compétences (17 à 31 tokens) ne sont pas touchées | P2 |
