# CTB — 09. Limites scientifiques et améliorations futures

## Limites des données

| Limite | Effet | Ce qui a été fait |
|---|---|---|
| Aucun refus, aucune liste présentée | pas de négatifs, pas de taux d'accord, pas de classifieur supervisé fiable | candidats `NON_ETIQUETE` ; métriques de rappel ; précision « observée » seulement |
| Disponibilité historique inconnue (statut = photo du 09/10/2026, aucune date de début) | catalogue anachronique ; fuite si l'on utilise le statut | statut réservé à la production, diagnostic de fuite chiffré, indicateurs `disponibilite_reelle_verifiee=0` |
| Horodatage à l'année | ordre intra-année inconnu ; pas de reconstitution de l'état au jour de la décision | split par année et par bénévole |
| Orientations multiples (jusqu'à 7 associations par décision) | Recall@3 plafonné | Recall normalisé, déduplication par association |
| Localisation : `31` ou inconnu (64 % des bénévoles) | proximité peu discriminante, aucune distance | signal départemental neutre si inconnu, jamais imputé |
| Pas de souhait de domaine ni de public | aucune affinité calculable sur ces axes | indicateurs `affinite_*_calculable=0`, domaine utilisé pour la diversité |
| Modes `004`–`015` absents des postes | correspondance de mode impossible pour ces souhaits | `modes_souhaites_absents_du_catalogue` |
| Codes non documentés (`type_permis=0`, tranche d'âge `003` dupliquée) | variables inutilisables | conservées, non traduites |
| Profil = état de l'export | souhaits éventuellement modifiés après l'orientation | non vérifiable ; documenté |
| Données pseudonymisées, pas anonymisées | risque de ré-identification | données hors Git (DVC local), rapports agrégés seulement |

## Limites de la méthode

- **Peu de signaux, beaucoup d'ex aequo** : 98 % des recommandations ont des ex aequo (11 en moyenne au rang 1). L'ordre dans un groupe d'ex aequo est pseudo-aléatoire et affiché comme tel.
- Pondérations **non calibrées** avec les conseillers ; seule l'ablation sur la validation les éclaire.
- Évaluation hors ligne biaisée vers la reproduction des choix passés ; une meilleure couverture n'est pas récompensée par Recall@k.
- Taille d'échantillon modeste (187 décisions en validation, 126 en test) : IC95 d'environ ±7 points sur Recall@5.

## Améliorations proposées (par priorité)

1. **Instrumenter l'intranet** (prérequis à tout apprentissage supervisé) : liste affichée et son ordre, horodatage, version de la méthode, ajouts, retraits avec motif et critères (type, horaires, mobilité, offre périmée…), note de la liste (0-5), décision finale, accord ou refus du bénévole.
2. **Historiser le catalogue** : dates de création, d'ouverture et de fermeture des postes, date de début, récurrence. Cela rend la disponibilité au jour J vérifiable et supprime l'anachronisme.
3. **Recueillir des souhaits de domaine et de public**, ainsi qu'un lieu de mission distinct du siège (ou une commune), pour des affinités et une proximité réelles.
4. **Revue qualitative** par les conseillers d'un échantillon de listes (y compris pour les bénévoles sans historique) afin de calibrer les poids et la pénalité de diversité.
5. **Challengers**, une fois des négatifs observés disponibles : régression logistique régularisée sur les correspondances encodées (encodage ajusté sur le train), puis éventuellement des modèles d'arbres, comparés sur les mêmes partitions. En attendant, une approche *positive-unlabeled* n'est envisageable qu'avec des hypothèses explicitement validées.
6. **Hybride popularité × souhaits** sous contrainte de couverture, à arbitrer avec le CTB (fidélité aux choix passés contre couverture des partenaires).
7. Corriger à la source le code `003` des tranches d'âge et documenter `type_permis=0`.

## Ce qui est prêt et ce qui ne l'est pas

| Prêt | Pas prêt |
|---|---|
| Pipeline reproductible et versionné (Git + DVC local) | Disponibilité réelle des missions |
| Gold canonique documenté, sans faux négatifs | Modèle supervisé |
| Baseline explicable, 3 à 5 associations distinctes, alertes | Pondérations validées par le métier |
| Protocole d'évaluation temporel avec références et IC | Mesure de l'accord des bénévoles en production |
