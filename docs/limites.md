# Limites connues du prototype

## Contenu

- **Modèles de champs** : brouillons tirés du texte du RGPD (art. 30, 33, 35…) ou propositions de travail, à valider par le DPO.
- **Référentiels** : les entrées issues du RGPD et du modèle de registre de la CNIL citent leur source et sont « à valider ». Les référentiels propres à l'établissement (services, finalités, sous-traitants, thématiques) sont vides.
- **Durées de conservation** : référentiel vide ; aucune durée n'a été reprise faute de vérification ligne par ligne d'une source officielle.
- **Statuts** (tâches, demandes, avis…) : propositions de travail à adapter.
- **Générateur de mentions** : trames fondées sur les articles 13 et 14 ; les modèles rédigés de la CNIL ne sont pas repris (voir `docs/generateur-mentions.md`).
- **Bibliothèque de clauses et grilles d'audit** : vides ; aucun référentiel contractuel ni d'audit n'est fourni.

## Fonctionnel

- Aucune évaluation automatique (conformité, risque, notification) : l'outil enregistre, organise et signale les informations absentes.
- Le délai de réponse aux demandes n'est pas calculé : l'échéance est saisie.
- Rapport d'activité : graphiques à l'écran seulement ; les exports contiennent les tableaux de valeurs. Pas encore de modèle de mise en page de l'établissement.
- Extraction de texte : PDF numériques, Word, Excel, ODT, texte, Markdown, courriels. Les PDF scannés et les images ne sont pas indexés (pas d'OCR).
- Structure des textes réglementaires : saisie manuelle des subdivisions.
- Pas de notifications ni de courriels envoyés.
- Pas d'import de données (seulement des exports et une sauvegarde JSON).

## Technique

- SQLite et exécution locale, un seul poste ; PostgreSQL conseillé pour la production.
- Tables créées au démarrage ; migrations (Alembic) à configurer avant la production.
- Authentification locale ; SSO à étudier avec la DSI.
- Mesures de sécurité de production à définir (voir `docs/securite.md`).
