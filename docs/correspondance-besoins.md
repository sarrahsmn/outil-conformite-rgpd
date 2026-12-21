# Correspondance entre besoins exprimés et réalisation

| Besoin exprimé | Réalisation | Où |
| --- | --- | --- |
| Outil autonome, sans dépendance à une IA ou à un service externe | aucun appel sortant, bibliothèques locales, CSP stricte | `app/main.py`, `app/static/vendor/` |
| Données fictives pendant le développement | bandeau, marquage des données, instances séparées, jeu « [FICTIF] » | `app/config.py`, `scripts/donnees_demo.py` |
| Ne jamais inventer ni remplir automatiquement | champs créés vides, statut « manquant », N/A justifié, aucune valeur déduite | `app/core/champs.py` |
| Provenance des informations | sources par champ (document de la GED + localisation, ou saisie directe), origine | `app/core/enregistrements.py` |
| Absence ≠ non-conformité | « Non renseigné », « Non répondu » ; mention explicite dans les listes, rapports et indicateurs | gabarits |
| Registre des traitements, AIPD, politiques, mentions | éléments génériques, registre exportable, versions | Documentation RGPD |
| Exercice des droits (art. 15 à 22, 7.3) | registre des demandes, confidentiel par défaut | `/elements/demande` |
| Violations de données | registre interne (art. 33.5) | `/elements/violation` |
| Audits | questionnaires, campagnes, réponses par service, rapport sans évaluation | `/audits` |
| Avis RGPD, Contrats, Sensibilisation | modules dédiés ; clauses et grilles vides ; boutons des agents grisés | `/elements/avis`, `/contrats`, `/elements/campagne_sensibilisation` |
| Générateur de mentions à partir de questions | règles art. 13/14 en JSON, trame à compléter, relecture par agent prévue en phase 2 | `/generateur` |
| Gestion de projet (inspiration Monday.com) | projets, tâches, checklist, dépendances, jalons ; vues tableau, Kanban, calendrier, Gantt, charge | `/taches`, `/projets` |
| Liens entre éléments | liens uniques bidirectionnels, tâches liées depuis chaque fiche | `app/core/services.py` |
| GED | import contrôlé, métadonnées, versions, texte extrait, recherche, structure des textes, sources pour agents | `/documents` |
| Référentiels centralisés, sources publiques fiables, « à valider » | référentiels avec source, état, archivage | `/referentiels` |
| Exports PDF, Word, Excel, JSON | représentation commune, « Non renseigné » imprimé | `app/core/exports.py` |
| Indicateurs sans mesure de performance individuelle | formules affichées, « non calculable » sans donnée, charge présentée comme outil de répartition | `app/core/indicateurs.py` |
| Sécurité (§8 et §9) | voir `docs/securite.md` | |
| SQLite + export JSON | SQLite, sauvegarde JSON, schémas | `schemas/` |
| Local, comptes et rôles locaux, pas de SSO | `127.0.0.1`, comptes locaux, 4 rôles | `app/web/auth.py`, `app/web/admin.py` |
| Mode revue pour le tuteur, désactivable, sans effet sur l'application | module indépendant, observations contextualisées, export | `app/revue/` |
| Rapport d'activité du DPO | consolidation sans double comptage, activités manuelles, éditeur, indicateurs documentés, figeage, historique, exports, archivage GED | `/rapports`, `docs/rapport-activite.md` |
| Préparer l'arrivée des agents | sources, « source pour agents », table des propositions, API en lecture, boutons grisés | `docs/architecture.md` |
