# CTB — Cas d’usage : assister le conseiller dans les orientations

**Support de formation ML · 15 décembre 2026**

## 1. Présentation de l’association

Le Centre Toulousain du Bénévolat (CTB) met en relation des personnes souhaitant s’engager bénévolement avec des associations partenaires qui proposent des missions. Une association peut proposer plusieurs postes, avec un type de mission, un mode de bénévolat et certaines contraintes pratiques. Une personne bénévole peut exprimer plusieurs souhaits et recevoir plusieurs orientations.

Le jeu pédagogique fourni provient d’un instantané de la base métier du **9 octobre 2026**. Il contient **911 fiches bénévoles, 158 associations, 277 postes et 1 749 orientations**. Une orientation est une proposition de mise en relation enregistrée ; elle ne prouve ni contact, ni acceptation, ni début de mission. Les 1 749 orientations représentent **1 705 couples bénévole–association distincts** sur toute la période.

## 2. Rôle des conseillers

Un conseiller accueille le candidat, renseigne avec lui sa fiche et ses souhaits, puis examine les missions des associations. Il tient compte des préférences déclarées, des contraintes et de sa connaissance concrète des partenaires. Il peut proposer plusieurs associations à contacter. La décision et l’échange avec le candidat restent humains.

## 3. Fonctionnement manuel actuel

Le conseiller connaît les postes et le contexte associatif, recherche les missions susceptibles de convenir et sélectionne les orientations. L’intranet permet déjà de filtrer des postes selon le type de mission et le mode de bénévolat. L’enregistrement d’une orientation peut déclencher l’envoi de courriels : **une suggestion calculée ne doit donc jamais être confondue avec une orientation confirmée**.

La connaissance des conseillers est une ressource précieuse pour l’apprentissage : les orientations passées indiquent ce qu’ils ont choisi de proposer. En revanche, la base ne conserve pas les propositions étudiées puis écartées à l’époque, ni un suivi exploitable des placements réalisés.

## 4. Besoin exprimé

> Lorsqu’une fiche bénévole est prête, présenter au conseiller une courte liste de **trois à cinq associations** susceptibles de convenir, chacune avec une mission pertinente et des raisons compréhensibles. Le conseiller peut accepter, retirer ou ajouter des propositions avant toute orientation effective.

La première tâche ML consiste à **classer des associations admissibles** à partir de la fiche du candidat, des missions et des choix historiques des conseillers. Elle vise une aide à la présélection. Elle ne prédit pas la probabilité qu’un placement se réalise. Les associations non orientées dans le passé ne constituent pas automatiquement des contre-exemples : certaines n’étaient peut-être pas disponibles ou n’ont simplement pas été examinées.

À terme, l’intranet recueillera une note globale de la liste de 0 à 5, le motif principal de chaque retrait et les **critères précis éventuellement sélectionnés** par le conseiller (type de mission, horaires, mobilité, etc.). Les ajouts manuels seront également conservés. Ces retours serviront à évaluer et à améliorer les futurs entraînements.

## 5. Attendus de la solution

| Attendu | Ce que doit voir ou pouvoir faire le conseiller |
|---|---|
| Liste courte | Plusieurs associations distinctes, chacune associée à un poste actuellement disponible. |
| Explication | Des raisons vérifiables : type et mode souhaités, domaine, contraintes compatibles ; signaler les informations incertaines. |
| Maîtrise humaine | Accepter, retirer avec motif et critères, compléter la liste, puis confirmer explicitement les orientations. |
| Continuité | Retrouver la recherche manuelle si le service de recommandation n’est pas disponible. |
| Évaluation | Comparer les nouvelles listes aux choix des conseillers et suivre les corrections, sans appeler le score « chance de placement ». |

Les choix historiques sont concentrés sur une partie des partenaires. Une solution qui suggère toujours les mêmes associations peut retrouver des orientations passées tout en laissant de côté des partenaires pertinents. La **couverture des associations** et les cas sans historique doivent donc être examinés avec les mesures de qualité de classement.

## 6. Les fichiers remis aux stagiaires

```mermaid
erDiagram
    ASSOCIATIONS ||--o{ POSTES : propose
    BENEVOLES ||--o{ ORIENTATIONS : recoit
    POSTES ||--o{ ORIENTATIONS : concerne
```

| Fichier | Lignes | Clé et contenu utile |
|---|---:|---|
| `associations.csv` | 158 | `association_id` ; alias fictif, domaine, taille par classes, zone grossière du siège, état actuel. |
| `benevoles.csv` | 911 | `benevole_id` ; année d’accueil, souhaits de types et modes séparés par `|`, mobilité, zone grossière. |
| `postes.csv` | 277 | `poste_id`, `association_id` ; type, mode, publics, contraintes, capacité par classes et état actuel. |
| `orientations.csv` | 1 749 | `orientation_id`, `benevole_id`, `poste_id`, `association_id`, année de l’orientation. |

Le quatrième fichier est indispensable : **`orientations.poste_id → postes.poste_id → associations.association_id`**. La colonne `association_id` de `orientations.csv` facilite la lecture, mais sa valeur doit toujours concorder avec celle du poste. Les codes de type, mode et domaine sont ceux des référentiels métiers ; leurs libellés contrôlés sont fournis dans les colonnes correspondantes. Les identifiants aléatoires sont cohérents **dans cette édition** du jeu ; un nouvel export les renouvelle.

## 7. Portée et limites des données

Les CSV suppriment les noms et prénoms, coordonnées, adresses exactes, dates de naissance, champs sociaux et professionnels, textes libres et descriptions originales qui pourraient contenir des informations identifiantes. Les dates sont réduites à l’année ; les effectifs sont regroupés en classes ; la zone géographique distingue seulement `31` de `inconnue_ou_hors31`. Les associations reçoivent des alias fictifs. L’export exclut aussi les noms et coordonnées des contacts associatifs.

**Ces données sont pseudonymisées et fortement minimisées, sans garantie d’anonymat irréversible.** Les relations par identifiant, les combinaisons rares et d’éventuelles sources externes peuvent toujours présenter un risque de rapprochement. Le dump source reste dans `backup` : il contient des données directement identifiantes et **ne doit pas être remis aux stagiaires**. La CNIL distingue explicitement pseudonymisation et anonymisation, notamment lorsqu’un identifiant permet encore d’isoler des personnes. [Référence CNIL](https://www.cnil.fr/fr/technologies/lanonymisation-de-donnees-personnelles).

Enfin, `statut_actuel` indique l’état au jour du dump, **pas** la disponibilité d’un poste ou d’une association lors d’une orientation en 2022–2026. Un poste peut être pourvu puis rouvert sans historique fiable de ces périodes. Les attributs de préférences et de poste sont considérés stables après leur instruction selon le métier, mais le catalogue historique des postes candidats n’est pas reconstituable. Les métriques hors ligne devront porter cette limite.

**Question directrice pour les stagiaires :** comment produire une liste utile et explicable, puis mesurer son intérêt, lorsque l’on connaît les choix passés des conseillers mais ni les propositions qu’ils ont écartées ni les placements finalement réalisés ?
