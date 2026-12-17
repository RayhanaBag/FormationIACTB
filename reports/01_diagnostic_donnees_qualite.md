# CTB — 01. Diagnostic des données et décisions Bronze / Silver

**Sources directes :** `docs/source/01_CTB_cas_usage.md` et `docs/source/02_Consignes_feuille_de_route_ML.md` (15/12/2026), quatre CSV de l'archive. **Date métier du dump : 09/10/2026**. Les décomptes proviennent de l'exécution des scripts fournis, et non d'une hypothèse.

## Finalité métier

L'outil cible classe 3 à 5 **associations distinctes**, avec un poste de chaque association et une justification lisible, soumis au conseiller. La suggestion ML n'est **pas** une orientation effective. L'enregistrement d'une orientation pouvant déclencher des courriels, une confirmation humaine distincte est obligatoire. Le dump n'observe ni les candidats rejetés, ni les placements aboutis.

## Inventaire & grains

| Table | Lignes | Grain | Clé |
|---|---:|---|---|
| Bénévoles | 911 | Fiche bénévole | `benevole_id` |
| Associations | 158 | Association référencée | `association_id` |
| Postes | 277 | Mission/poste proposé par association | `poste_id` |
| Orientations | 1 749 | Événement d'orientation vers un poste | `orientation_id` |

**Relations validées :** `orientations.benevole_id` → `benevoles`, `orientations.poste_id` → `postes`, `postes.association_id` → `associations`, et `orientations.association_id = postes.association_id` : **0 anomalie sur chacun des quatre contrôles**. Clés primaires dupliquées : **0**.

**Granularité :** 1 749 événements → **1 705 paires bénévole/association** ; les 44 événements supplémentaires portent sur des postes distincts d'une association déjà proposée à la même personne. Ils ne doivent pas être supprimés des événements mais doivent être agrégés pour compter les associations distinctes dans un Top-5.

**Couverture :** 874 bénévoles ont au moins une orientation, 37 n'en ont aucune ; 86 associations ont reçu au moins une orientation. 102 associations proposent au moins un poste et 56 n'en proposent aucun dans ce fichier. À la date du dump, 75 associations et 151 postes portent `statut_actuel=1`, mais seulement **48 associations disposent d'au moins un poste actif dans une association active** (150 postes correspondants).

## Points de qualité sans suppression

Les signalements ci-dessous **ne sont pas nécessairement des erreurs**. Plusieurs constats peuvent concerner une même fiche ou orientation ; ils ne sont pas indépendants.

| Contrôle | Occurrences | Qualification |
|---|---:|---|
| Véhicule personnel déclaré et permis non déclaré | 16 | À clarifier : conduite par un tiers, erreur, ou autre cas |
| Type de permis non nul sans permis déclaré | 2 | À clarifier |
| Permis déclaré mais code `type_permis=0` | 291 | Le sens de `0` n'est pas documenté ; ne pas coder comme « absence de permis » |
| Poste exigeant un véhicule sans exigence de permis explicite | 7 | À clarifier : logique métier éventuelle |
| Poste exigeant un permis, type requis codé `0` | 25 | Typologie du permis non détaillée |
| Orientation vers un type hors souhaits déclarés | 18 | Pas forcément une anomalie : arbitrage conseiller possible |
| Orientation vers un mode hors souhaits déclarés | 53 | Idem |
| Orientation vers un poste exigeant un permis non déclaré | 74 | Vérifier si condition réellement éliminatoire |
| Orientation vers un poste exigeant un véhicule non déclaré | 84 | Vérifier si condition réellement éliminatoire |
| **Total des signalements** | **570** | **Nombre d'alertes, et non de lignes erronées** |

**Vérifications complémentaires :** toutes les listes multivaluées découpées par `|` sont dépourvues de doublons internes et de jetons vides ; codes/libellés des types, modes et domaines affichent une correspondance univoque dans les fichiers fournis. Les années d'orientation sont égales à l'année d'accueil dans 1 742 cas, postérieures dans 7 cas et antérieures dans 0 cas.

**Référentiels incomplets dans l'export :** le souhait de type `017` apparaît chez 7 bénévoles, sans aucun poste de ce type dans le dump ; les modes de souhait `004` à `015` ne figurent pas dans les 3 modes des postes (`001` à `003`). Impossible de conclure qu'il s'agit de codes invalides : le référentiel complet manque.

**Concentration historique :** les 5 associations les plus fréquemment orientées concentrent **775 / 1 749 = 44,31 %** des événements. En évaluation, suivre aussi la couverture des partenaires et la concentration, et pas seulement le rappel @5.

## Ce qui a été appliqué

**Bronze :** copie binaire des 4 CSV, métadonnées d'archive, hash SHA-256 de chaque fichier, batch déterministe `ctb_20261009_45c9e74fa5ed`, empreinte de chaque ligne physique, schéma et nombre de lignes ; aucune altération. Le fichier `verification.json` évoqué dans le sujet n'est **pas fourni** dans cette archive ; le manifeste de l'ingestion n'est pas une reproduction de ce fichier absent.

**Silver :** clé primaire et étrangère, booléens contrôlés, années entières, catégories codées conservées avec leurs zéros initiaux, relations M:N `benevole_types_souhaites`, `benevole_modes_souhaites`, `poste_publics` et tables cœur `benevoles`, `associations`, `postes`, `orientations`. Les colonnes multivaluées sont retirées des tables normalisées et conservées sous forme relationnelle ; l'empreinte permet de revenir à l'enregistrement brut. Aucun évènement d'orientation n'est dédupliqué sur le seul bénévole ou la seule association. Les alertes métier sont enregistrées dans `quality_events`.

| Table Silver | Lignes |
|---|---:|
| `benevoles` | 911 |
| `associations` | 158 |
| `postes` | 277 |
| `orientations` | 1 749 |
| `benevole_types_souhaites` | 1 548 |
| `benevole_modes_souhaites` | 1 301 |
| `poste_publics` | 355 |

## Limites importantes

- `statut_actuel` est l'état du **09/10/2026**, et non un historique d'ouverture/fermeture. L'utiliser comme preuve de la disponibilité en 2022 serait une **fuite temporelle**.
- La granularité des dates est l'**année**, pas le jour. On ne peut pas retrouver les propositions réellement examinées à chaque décision.
- La zone `inconnue_ou_hors31` est un regroupement volontaire ; aucune distance géographique fiable n'est calculable.
- Les noms et les textes libres des personnes/missions ne sont pas disponibles ; ne pas revendiquer une compréhension sémantique ou des prédictions de réussite d'une mission.
- Ces données sont **pseudonymisées**, pas garanties anonymes. Ne jamais inclure le dump d'origine identifiant dans les rendus pédagogiques.
