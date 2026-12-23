# Générateur de mentions d'information

## Fonctionnement

1. L'utilisateur répond à six questions (collecte directe ou indirecte, base légale, désignation d'un
   délégué, transferts hors UE, décision automatisée, traitement automatisé).
2. L'outil sélectionne les éléments d'information exigés par l'**article 13** (collecte directe) ou
   l'**article 14** (collecte indirecte) du RGPD et les assemble en une trame.
3. Une fois les questions répondues, l'outil affiche les **précisions** utiles (responsable, DPO,
   finalités, destinataires, durées, modalités d'exercice des droits, retrait du consentement,
   autorité de contrôle, etc., selon les réponses). Chaque précision remplit le passage
   « [À compléter : …] » correspondant. Une précision laissée vide reste « [À compléter : …] » :
   l'outil n'invente ni finalité, ni durée, ni destinataire, ni coordonnées.
4. Les précisions peuvent être **proposées** à partir de deux sources, toujours visibles et modifiables :
   - les **paramètres de l'établissement** (`/parametres/etablissement`), saisis une fois par
     l'équipe (responsable du traitement, DPO, modalités d'exercice des droits, autorité de contrôle) ;
   - une **fiche de traitement** choisie au départ (finalités, catégories de données, destinataires,
     transferts, durées). Si la fiche n'indique qu'une base légale, la question correspondante est
     pré-cochée.
5. La mention peut être enregistrée (brouillon à relire et valider). Sa provenance est conservée :
   générateur, version des règles, réponses, précisions et leur origine (paramètre, fiche ou saisie),
   personne. La mention est liée à la fiche de traitement utilisée.

## Règles appliquées (source : RGPD)

| Élément | Article 13 | Article 14 | Condition |
| --- | --- | --- | --- |
| Responsable du traitement | 13.1.a | 14.1.a | toujours |
| Délégué à la protection des données | 13.1.b | 14.1.b | si un délégué est désigné |
| Finalités et base juridique | 13.1.c | 14.1.c | toujours |
| Intérêts légitimes | 13.1.d | 14.2.b | base 6.1.f |
| Catégories de données | — | 14.1.d | collecte indirecte |
| Destinataires | 13.1.e | 14.1.e | toujours |
| Transferts hors UE | 13.1.f | 14.1.f | si transfert |
| Durée de conservation | 13.2.a | 14.2.a | toujours |
| Droits | 13.2.b | 14.2.c | toujours ; opposition (art. 21.1) si base 6.1.e ou f ; portabilité (art. 20) si base 6.1.a ou b et traitement automatisé |
| Retrait du consentement | 13.2.c | 14.2.d | base 6.1.a |
| Réclamation auprès d'une autorité de contrôle | 13.2.d | 14.2.e | toujours |
| Caractère obligatoire de la fourniture | 13.2.e | — | collecte directe |
| Source des données | — | 14.2.f | collecte indirecte |
| Décision automatisée | 13.2.f | 14.2.g | si décision automatisée |

Pour une collecte indirecte, le délai d'information de l'article 14.3 est rappelé.

## Limites

- Les modèles de mentions rédigés par la CNIL n'ont pas été repris : leurs textes complets n'ont pas pu
  être récupérés et vérifiés. Les trames reprennent donc la structure des articles 13 et 14.
- Le consentement explicite de l'article 9.2.a n'est pas distingué ; un traitement à bases multiples
  demande une trame par base ou une adaptation manuelle.
- Règles à valider par le DPO.

## Modifier les règles

Fichier `app/seed/generateur_mentions.json` : questions (`questions`), blocs (`blocs`, avec
`reference`, `si` pour les conditions, `seulement` pour réserver un bloc à un type de collecte),
formulations des bases légales (`bases_legales`), droits conditionnels (`droits_conditionnels`) et
précisions (`precisions` : `cle`, `libelle`, `aide`, `si` / `seulement`, `parametre` ou `fiche` pour la
valeur proposée, `remplace` = texte exact du passage « [À compléter : …] » remplacé).
Redémarrer l'application après modification. Incrémenter `version` : elle est enregistrée avec chaque
mention créée.

## Phase 2

Une relecture par un agent spécialisé RGPD, hébergé par l'établissement et soumise à validation
humaine, est prévue (bouton grisé).
