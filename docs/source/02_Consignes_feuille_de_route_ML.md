# CTB — Travail demandé : concevoir la feuille de route ML

**Consignes aux stagiaires · 15 décembre 2026**

## Votre mission

Vous intervenez pour le CTB. À partir du [cas d’usage](01_CTB_cas_usage.md) et des quatre CSV, proposez une **feuille de route scientifique, réalisable et compréhensible par les conseillers**. Elle doit aller de l’ingestion du jeu de données jusqu’au choix argumenté d’une première méthode de classement et de ses métriques. Il s’agit d’un plan d’étude et d’expérimentation : aucune performance de modèle n’est fournie ni attendue sans expérience réellement exécutée.

La sortie cible est une liste de **trois à cinq associations différentes**, avec une mission et une explication pour chacune. Le modèle apprend à retrouver et à améliorer la présélection humaine. Le résultat réel d’un placement n’est pas observé dans les données.

## 1. Comprendre les données avant de modéliser

Commencez par un schéma des relations et un tableau des colonnes utiles. Vérifiez les nombres de lignes, l’unicité des quatre clés primaires et les jointures suivantes :

| Relation à contrôler | Résultat attendu |
|---|---|
| `orientations.benevole_id → benevoles.benevole_id` | Chaque orientation renvoie à une fiche existante. |
| `orientations.poste_id → postes.poste_id` | Chaque orientation renvoie à une mission existante. |
| `postes.association_id → associations.association_id` | Chaque mission appartient à une association. |
| `orientations.association_id` comparé à celui du poste | Concordance sur toutes les lignes. |

Pour ce jeu, les effectifs de référence sont **911, 158, 277 et 1 749 lignes** dans l’ordre bénévoles, associations, postes et orientations. Les souhaits séparés par `|` sont des **ensembles de catégories**, pas des phrases à vectoriser telles quelles. `verification.json` consigne le nombre de lignes et l’empreinte de chaque CSV.

**À produire :** schéma de jointure, inventaire des colonnes, premiers comptages, contrôle des valeurs absentes, ambiguës ou rares, et description du grain d’une ligne dans chaque fichier.

## 2. Ingestion et qualité : Bronze puis Silver

Décrivez comment importer les CSV en conservant une copie fidèle en Bronze. Tracez la date de l’export, les empreintes des fichiers, le lot d’ingestion et les anomalies sans altérer la source. Pour Silver, proposez des types explicites, la validation des codes de référentiel, la normalisation des valeurs booléennes et le découpage des préférences multiples. Conservez des tables logiques `benevoles`, `associations`, `postes`, `orientations` et, si vous éclatez les souhaits, des tables de liaison distinctes.

Une orientation vers deux postes d’une même association est **deux événements**, mais ne doit pas compter comme deux associations distinctes dans une liste courte. Précisez votre stratégie pour les doublons stricts et pour les événements distincts. Aucune ligne ne doit être supprimée seulement parce que le bénévole possède plusieurs orientations.

**À produire :** plan de qualité avec contrôles bloquants et non bloquants, règles de déduplication et artefacts Bronze/Silver versionnés.

## 3. Définir Gold, les candidats et les labels

Proposez le grain des exemples à classer : **une décision d’orientation × une association candidate**, reliée à ses missions. Séparez la préparation des variables disponibles au moment de la décision, les associations effectivement orientées et les offres qui auraient pu être candidates. Expliquez comment retenir un poste pertinent par association **sans utiliser le poste choisi comme variable prédictive**.

| Question scientifique | Ce qu’il faut justifier |
|---|---|
| Quel est le signal positif ? | Une orientation effectivement décidée vers une association. |
| Que vaut une association sans orientation ? | « Non observée » : elle n’est ni un échec ni une incompatibilité démontrée. |
| Quelles missions étaient ouvertes autrefois ? | Le dump ne conserve pas d’historique fiable d’ouverture/fermeture. `statut_actuel` et `dateCreation` ne doivent pas inventer cet historique. |
| Quelles décisions sont prises plus tard ? | `annee_orientation` peut différer de `annee_accueil` ; une fiche peut avoir plusieurs événements. Les CSV ne contiennent pas l’horodatage exact. |

Concevez un Gold **canonique avant encodage** et documentez ses clés, ses colonnes, les valeurs inconnues, la source et la date de disponibilité de chaque variable. Si vous échantillonnez des associations non orientées pour un essai, nommez-les « non étiquetées », documentez vos hypothèses et mesurez la sensibilité de vos résultats à cet échantillonnage. Un modèle supervisé fiable de « retenu / rejeté » sera plus crédible lorsque l’intranet enregistrera les suggestions réellement vues et les retraits motivés.

**À produire :** dictionnaire Gold, règles de constitution des exemples et tableau des risques de fuite d’information.

## 4. Préparer les variables et leur versionnement

Étudiez les familles suivantes : type et mode souhaités, correspondances avec le poste, domaine de l’association, publics, permis/véhicule, taille de l’association, capacité de mission et zone très grossière. Distinguez **règle d’éligibilité** et **variable de classement** : une contrainte n’est éliminatoire qu’après validation métier. La zone `inconnue_ou_hors31` regroupe volontairement les adresses manquantes et les quelques départements extérieurs ; elle ne permet pas de calculer une distance fiable.

Envisagez un encodage multi-étiquette des souhaits, un `OneHotEncoder` pour les catégories nominales, des variables de correspondance bénévole–mission et des indicateurs de valeurs inconnues. Expliquez comment traiter les catégories nouvelles et les effectifs rares. Ajustez imputation, regroupement des catégories et encodage **sur le train uniquement**, dans un pipeline reproductible. Écartez les identifiants aléatoires comme prédicteurs, ainsi que les attributs personnels absents de l’export. Les textes libres ont été exclus pour protéger les personnes ; ne prétendez pas mesurer une adéquation sémantique fine avec ces CSV.

Prévoyez un versionnement qui relie chaque extraction, schéma, transformation, découpage, modèle et rapport d’évaluation. Vous pouvez proposer Git pour le code et DVC pour les jeux de données dans un stockage à accès restreint. Le dump source ne doit pas circuler avec les supports pédagogiques.

**À produire :** table des variables retenues/écartées avec justification, plan de transformations, schéma de versionnement et manifeste d’expérience.

## 5. Comparer les méthodes de manière loyale

Commencez par une **référence métier simple** : filtrage type/mode et contraintes validées, puis classement explicable. Définissez ensuite une baseline ML, par exemple une régression logistique régularisée sur les correspondances encodées. Une forêt aléatoire et XGBoost peuvent être des challengers **si** le nombre d’exemples correctement définis permet une comparaison robuste. Ne promettez pas qu’un modèle plus complexe fera mieux.

Séparez l’entraînement, la validation et le test selon le **temps**, en gardant les événements d’un même bénévole dans le même ensemble. Les CSV donnent l’année, pas la date exacte : discutez ce que cette granularité permet de faire et ce qu’elle empêche. Fixez la méthode et les hyperparamètres avec le train/validation ; ne consultez le test final qu’une fois pour évaluer la méthode retenue. Comparez chaque candidat sur la **même définition des exemples et les mêmes partitions**.

**À produire :** tableau d’expériences prévues, hypothèses testées, baseline, modèles challengers, protocole de séparation et condition de choix du modèle final.

## 6. Choisir les métriques correspondant à l’usage

Une accuracy globale sur des milliers de couples artificiellement étiquetés serait trompeuse. Le conseiller lit les **trois à cinq premières associations**, donc les mesures doivent porter sur le classement en tête de liste :

| Mesure possible | Question à laquelle elle répond | Précaution |
|---|---|---|
| `Recall@3` et `Recall@5` | Quelle part des associations historiquement orientées apparaît dans la liste courte ? | Les associations disponibles à cette époque ne sont pas connues. |
| `Precision@3` et `Precision@5` | Quelle part des propositions correspond à un choix observé du conseiller ? | Un non-choix historique n’est pas une preuve d’inadéquation : annoncer une **précision observée**, sous hypothèses. |
| `NDCG@5` | Les choix observés apparaissent-ils plutôt en haut de liste ? | Plusieurs missions peuvent appartenir à la même association ; dédupliquer avant calcul. |
| Couverture et concentration | Le modèle propose-t-il différents partenaires, dont des associations peu orientées ? | Une bonne moyenne peut masquer une concentration sur quelques partenaires. |
| Taux d’ajout/retrait, note globale | La liste est-elle utile aux conseillers sur de nouvelles fiches ? | Ces retours n’existent pas dans le dump ; prévoir leur collecte future. |

Présentez un calcul illustratif simple sur une **liste fictive** et expliquez pourquoi la même métrique peut raconter une autre histoire selon le nombre de choix connus par bénévole. Définissez avec le CTB des seuils de décision **après** avoir mesuré la baseline. Ajoutez une revue qualitative de propositions : compatibilité réelle, raisons affichées, cas sans historique et erreurs de catalogue.

**À produire :** tableau des métriques, formule ou exemple pour au moins deux d’entre elles, protocole de revue par les conseillers et limites de l’évaluation hors ligne.

## 7. Restituer une feuille de route lisible

Votre document final doit permettre à un conseiller et à une équipe technique de comprendre les décisions proposées. Structure recommandée :

1. **Objectif métier et sortie attendue** ; ce que « orientation » permet réellement d’observer.
2. **Inventaire et risques des données** ; confidentialité, jointures et état historique des postes.
3. **Étapes Bronze → Silver → Gold**, avec contrôles et artefacts à chaque sortie.
4. **Stratégie de candidats, variables et labels**, notamment l’absence de négatifs fiables.
5. **Protocole d’expérimentation** : baseline, modèles, séparation temporelle et prévention des fuites.
6. **Métriques et critères de choix**, puis explicabilité et revue humaine.
7. **Mise en service progressive** : suggestions sans envoi automatique, feedback des conseillers, nouveaux entraînements et retour au filtre métier si nécessaire.

Terminez par une liste courte des **décisions à valider avec le CTB** : contraintes réellement éliminatoires, lieu de mission quand il diffère du siège et arbitrage entre couverture des partenaires et fidélité aux choix historiques.

## Critères d’appréciation de votre feuille de route

| Critère | Ce qui est attendu |
|---|---|
| Cohérence métier | Une recommandation est distincte de l’orientation décidée et du placement réel. |
| Solidité scientifique | Candidats et labels explicités, absence de faux négatifs certains et de fuite temporelle. |
| Qualité des données | Relations vérifiées, règles de transformation et versionnement reproductibles. |
| Choix du modèle | Baseline et challengers comparables, complexité justifiée par une amélioration mesurée. |
| Utilité pour les conseillers | Liste courte, raisons vérifiables, contrôle humain et indicateurs compréhensibles. |

**Pour aller plus loin :** proposez comment les critères précis sélectionnés lors d’un retrait pourraient guider une nouvelle version du modèle, tout en séparant une offre périmée d’une vraie inadéquation pour un bénévole donné.
