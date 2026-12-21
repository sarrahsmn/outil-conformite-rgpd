# Rapport de tests

Date : 21/12/2026. Environnement : Linux, Python 3.13, SQLite 3.53 (FTS5 disponible).
Les tests ont été exécutés sur une base et un dossier de fichiers temporaires.

## Tests automatisés

Commande : `python -m pytest` — **188 tests réussis, 0 échec**.

| Fichier | Nombre | Ce qui est vérifié |
| --- | --- | --- |
| `test_securite.py` | 11 | redirection sans connexion, installation verrouillée, refus de connexion journalisé, jeton anti-CSRF obligatoire, en-têtes de sécurité et absence de CDN, rôle lecteur sans écriture, élément confidentiel invisible (fiche, liste, recherche, API), modification simultanée refusée, chemins de fichiers protégés, contrôle des fichiers, mots de passe hachés |
| `test_champs.py` | 6 | statut « manquant » des champs vides, « non applicable » exige une justification, création sans aucun champ rempli, sources enregistrées et affichées |
| `test_elements.py` | 23 | pour chacun des 15 types : création, saisie, lignes de tableau, validation, tous les exports ; versions figées et comparaison ; registres et leurs exports ; liens bidirectionnels sans doublon ; parent/enfant ; archivage et restauration réservée à l'administrateur |
| `test_ged.py` | 7 | import txt, docx, xlsx, extraction et recherche (accents ignorés) ; refus d'un faux PDF et d'un exécutable ; refus d'un document déclaré avec données personnelles ; versions, téléchargement et journalisation ; document confidentiel ; structure d'un texte |
| `test_projets.py` | 5 | projet, tâches, checklist, dépendances, 5 vues ; changement de statut (Kanban) et de dates (Gantt) ; dates incohérentes refusées ; tâche liée à un avis ; droits du contributeur |
| `test_rapport.py` | 6 | consolidation sans double comptage avec activité manuelle rattachée ; masquage des éléments confidentiels et vue agrégée ; exclusion d'une activité ; validation qui fige le contenu et archive le PDF dans la GED ; exports PDF, Word, Excel, JSON ; reprise du plan sans les textes |
| `test_generateur.py` | 5 | réponses incomplètes, articles 13 et 14, blocs conditionnels (retrait du consentement, opposition, portabilité, source, transferts), création d'une mention avec sa provenance |
| `test_audits_dossiers_revue.py` | 4 | campagne d'audit complète et rapport (« Non répondu »), dossier de contrôle ZIP et manifeste, mode revue (dépôt, liste, exports, page externe refusée), mode revue désactivable et jamais en production |
| `test_pages.py` | 118 | affichage de toutes les pages pour l'administrateur et le lecteur (refus attendus pour les créations), modification d'un modèle de champs, ajout et validation d'une entrée de référentiel, création de compte |
| `test_schemas.py` | 3 | validité des schémas JSON ; exports d'éléments et du rapport conformes aux schémas |

## Vérifications dans un navigateur

Chrome sans interface (Playwright), sur le jeu de démonstration :

- tableau de bord, Kanban, Gantt, calendrier, éditeur de rapport, générateur, fiche de traitement :
  affichage vérifié sur captures d'écran ;
- glisser-déposer d'une carte du Kanban : statut enregistré (requête 200) ;
- mode revue : ouverture du panneau, pointage d'un élément, enregistrement, affichage dans la liste ;
- console : une erreur de police bloquée par la CSP (icônes du calendrier) a été corrigée.

## Non vérifié

- Navigateurs autres que Chrome, affichage sur Windows ou macOS, écrans mobiles.
- Ouverture des fichiers Word et Excel produits dans Microsoft Office (seule leur structure est vérifiée).
- Déplacement des barres du Gantt à la souris (la route serveur est testée).
- Charge, volumétrie importante, accès simultanés réels de plusieurs personnes.
- Tests de sécurité approfondis (audit, test d'intrusion).
