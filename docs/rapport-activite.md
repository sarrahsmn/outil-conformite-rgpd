# Rapport d'activité du DPO

## Objet

Produire un rapport d'activité sur une période choisie à partir de ce qui est déjà enregistré dans
l'outil, complété par des activités saisies à la main et par des textes rédigés par l'équipe.
Aucun texte n'est rédigé par l'outil. Les boutons d'agent sont grisés (« Prévu en phase 2 »).

## Consolidation des activités

Source : le journal de l'application (créations, modifications, validations, archivages, nouvelles
versions de documents, commentaires…) pour les éléments des modules suivants.

| Catégorie | Types d'éléments |
| --- | --- |
| Exercice des droits | demandes |
| Violations de données | violations |
| Audits de conformité | campagnes, questionnaires, réponses des services |
| Registre des traitements | fiches de traitement |
| AIPD | analyses d'impact |
| Avis RGPD | avis |
| Contrats et analyses contractuelles | contrats, analyses |
| Clauses | clauses types, rédactions |
| Sensibilisation | campagnes, contenus |
| Politiques et mentions | politiques, mentions |
| Projets et tâches | projets, tâches |
| Documents (GED) | documents |
| Autres activités | activités saisies à la main |

Règles :

1. **Une activité = un élément distinct** ayant au moins un événement dans la période. Dix
   modifications d'une même fiche comptent pour une activité (le détail des actions est conservé).
2. **Activités manuelles** : saisies dans « Activités saisies manuellement ». Si elles sont rattachées
   à un élément déjà consolidé, elles le **complètent** et ne sont **pas recomptées**.
3. **Droits** : seuls les éléments que la personne qui consulte peut voir sont consolidés.
4. **Confidentialité** : un élément confidentiel n'apparaît que par son type et son identifiant
   (« Demande d'exercice de droits dem-0003 (confidentiel) »), jamais par son intitulé.
5. **Niveau de détail** : « agrégé » (par défaut) donne des nombres par type, sans aucun intitulé ;
   « détaillé » liste les éléments.
6. **Sélection** : chaque activité peut être retirée du rapport dans l'éditeur.
7. **Provenance** : chaque activité indique son origine (historique de l'application, nombre
   d'événements, ou saisie manuelle par telle personne à telle date).

## Indicateurs

Chaque indicateur affiche son mode de calcul. Sans donnée, il est « non calculable » (jamais 0 par
défaut). Aucun indicateur ne mesure la qualité du travail, un niveau de conformité ou la
performance individuelle.

| Indicateur | Calcul |
| --- | --- |
| Nombre d'activités consolidées | éléments distincts avec un événement dans la période + activités manuelles non rattachées |
| Répartition par catégorie | activités consolidées regroupées par catégorie |
| Demandes reçues | demandes dont la « Date de réception » est dans la période ; celles sans date sont signalées et non comptées |
| Demandes répondues | demandes dont la « Date de réponse » est dans la période |
| Demandes par droit invoqué | mentions de chaque droit parmi les demandes reçues |
| Violations enregistrées | violations dont la « Date de prise de connaissance » est dans la période |
| Campagnes d'audit clôturées | campagnes dont la « Date de clôture » est dans la période ; nombre de saisies de réponses |
| Documents ajoutés à la GED | documents créés dans la période ; versions déposées |
| Avis, analyses contractuelles, contenus de sensibilisation, AIPD, fiches : ouverts / validés | créations / validations de version dans la période (historique) |
| Campagnes de sensibilisation actives | campagnes dont la période chevauche celle du rapport |
| Avancement des projets | par projet : tâches « terminé » ÷ tâches ayant un statut (état au moment du calcul) |
| Suivi des recommandations | parmi les avis et analyses portant des recommandations et suivis par des tâches liées, part dont toutes les tâches sont terminées |
| Évolution mensuelle | activités par mois de leur premier événement dans la période |

Les indicateurs fondés sur des dates saisies (réception, réponse, clôture…) dépendent de la saisie de
ces dates : l'outil ne les déduit jamais.

## Éditeur

- Période, intitulé, niveau de détail, confidentialité du rapport.
- Plan : sections et sous-sections ordonnées ; pour chacune, un texte rédigé et éventuellement un
  bloc de données (activités d'une catégorie, indicateurs retenus, évolution, activités manuelles).
  Un plan de départ est proposé ; il est entièrement modifiable.
- Choix des activités et des indicateurs.
- Reprise du plan d'un rapport précédent (sans ses textes).

## Brouillon, validation, historique

- **Brouillon** : recalculé à chaque consultation.
- **Validation** : le contenu est figé (instantané). Il ne change plus, même si les données
  évoluent, et ne peut plus être modifié. Option : archivage du PDF dans la GED (document lié au rapport).
- La liste des rapports constitue l'historique.

## Exports

PDF et Word (rapport complet), Excel (tableaux d'indicateurs uniquement), JSON (contenu complet,
schéma `schemas/rapport-activite.schema.json`). Les graphiques sont affichés à l'écran ; les exports
contiennent les tableaux de valeurs correspondants. Un modèle de mise en page de l'établissement
pourra être ajouté (`gabarits/modele.docx`) quand il sera fourni.
