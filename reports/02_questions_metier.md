# CTB — 02. Questions métier, faits observés, décisions proposées

**Statut :** hypothèses techniques proposées, **non validées** par les conseillers CTB. Ne pas les présenter comme des règles du CTB.

| Priorité | Question à faire valider | Pourquoi ? | Politique conservatoire appliquée au prototype |
|---|---|---|---|
| P0 | Les souhaits de **type** et de **mode** sont-ils des critères d'exclusion ou seulement de préférence ? | 18 orientations hors type ; 53 hors mode. | Features de correspondance, **aucune exclusion automatique**. |
| P0 | L'absence de permis ou de véhicule est-elle éliminatoire lorsqu'un poste l'exige ? Existe-t-il des exceptions documentées ? | 74 orientations malgré absence de permis déclaré ; 84 malgré absence de véhicule déclaré. | Afficher un drapeau de compatibilité déclarative ; **pas d'exclusion définitive**. |
| P0 | Comment connaître la **disponibilité au moment exact de chaque recommandation** et le lieu réel d'exercice ? | Un seul `statut_actuel` par poste et association ; zone = siège uniquement. | Candidats du **dump 09/10/2026** séparés de l'historique ; ne pas faire d'évaluation historique illégitime. |
| P0 | Confirme-t-on qu'une **orientation enregistrée** est un signal positif de présélection, sans preuve de prise de poste ? | Le dataset ne suit pas les placements réussis. | Oui au sens **défini dans le sujet**, jamais un label de placement réussi. |
| P1 | À quoi correspondent exactement `type_permis=0`, `type_permis_requis=0`, et les codes de modes `004` à `015` ? | 291 personnes avec permis et code type 0 ; 25 postes avec permis requis et type 0 ; modes souhaités sans poste de même code. | Codes conservés tels quels ; aucune équivalence imaginée. |
| P1 | Doit-on pénaliser une association souvent orientée afin d'améliorer la diversité, et selon quel seuil acceptable ? | Les 5 associations les plus orientées totalisent 44,31 % des événements. | Mesurer couverture, concentration et rappel, sans rééquilibrage artificiel avant validation. |
| P1 | Quelles sont les règles sur les missions expirées, capacité/places restantes et missions à plusieurs lieux ? | L'export donne une capacité par classe, mais aucun historique d'ouverture. | Indicateurs descriptifs seulement ; pas de calcul de places réellement disponibles. |
| P1 | Le CTB peut-il enregistrer le **jeu de candidats effectivement affichés**, l'heure, les retraits/ajouts et les motifs ? | Les associations non orientées aujourd'hui ne sont pas des négatifs sûrs. | Instrumentation proposée pour rendre une évaluation supervisée plus solide à terme. |

## Propositions d'arbitrage soumises au CTB

1. Distinguer **admissibilité prouvée** (règles éliminatoires explicitement validées) et **score de pertinence** (correspondance souhaits/type/mode).
2. En cas de doute sur une exigence de permis/voiture, **alerter le conseiller** plutôt que masquer silencieusement l'association.
3. Lors de toute suggestion, enregistrer un identifiant de session, l'horodatage complet, l'identité pseudonymisée du bénévole, la liste des postes candidats effectivement actifs, l'ordre affiché, les scores/raisons, et la décision finale du conseiller.
4. Permettre le **retour à la recherche manuelle** ; ne déclencher aucun courriel avant confirmation de l'orientation.
5. Reconnaître que le dump de 2026 ne permet pas de confirmer des *vrais négatifs* historiques ni la disponibilité historique ; ne pas annoncer de performance hors ligne validée tant que ces hypothèses ne sont pas traitées.
