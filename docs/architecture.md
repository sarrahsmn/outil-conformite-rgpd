# Architecture du prototype

## Vue d'ensemble

Application web monolithique, exécutée en local, sans service externe.

- **Serveur** : Python, FastAPI (Starlette), gabarits Jinja2 rendus côté serveur.
- **Interface** : HTML, CSS et JavaScript sans framework ; htmx pour quelques interactions ;
  SortableJS (Kanban), FullCalendar (calendrier), Frappe Gantt (Gantt), Chart.js (graphiques).
  Tout est servi par l'application : la politique de sécurité du contenu (CSP) interdit les ressources externes.
- **Données** : SQLite (mode WAL, clés étrangères actives), table plein texte FTS5 pour la recherche
  (accents ignorés). Les fichiers déposés sont stockés à part, dans `instance/<env>/fichiers/`.
- **Exports** : ReportLab (PDF), python-docx (Word), openpyxl (Excel), JSON.

PostgreSQL est conseillé pour la production (accès simultanés, sauvegardes, droits). Le code
utilise SQLAlchemy ; seules la recherche plein texte (FTS5) et quelques filtres sur des colonnes JSON
sont propres à SQLite et devront être adaptés.

## Arborescence

```
app/
  config.py            paramètres (APP_ENV, dossiers d'instance, clé de session générée)
  db.py                moteur SQLite, création des tables et de l'index FTS5
  models.py            tables
  core/                logique sans HTTP
    champs.py          objet Champ (valeur, statut, sources) et règles de qualité
    types.py           registre des types d'éléments métier
    enregistrements.py création, saisie, versions, export JSON des éléments
    services.py        identifiants, journal, liens, référentiels, recherche
    securite.py        mots de passe, rôles, visibilité des éléments confidentiels, CSRF
    fichiers.py        contrôle, stockage et extraction de texte des fichiers
    ged.py             versions de documents, archivage des documents produits
    exports.py         PDF, Word, Excel, JSON depuis une représentation commune
    indicateurs.py     indicateurs du tableau de bord
    rapport.py         consolidation et indicateurs du rapport d'activité du DPO
    generateur.py      générateur de mentions (règles en JSON)
  web/                 routes et pages, une par module
  revue/               mode revue (module indépendant, retirable)
  seed/                référentiels, modèles de champs et règles du générateur initiaux
  templates/           gabarits Jinja2
  static/              CSS, JS, bibliothèques locales (vendor/)
scripts/donnees_demo.py  jeu de données fictives
schemas/               schémas JSON des formats d'échange
tests/                 tests automatisés (pytest)
```

## Modèle de données

| Table | Rôle |
| --- | --- |
| `utilisateurs` | comptes locaux, rôle, service |
| `referentiels`, `entrees_referentiel` | listes communes ; chaque entrée a une source, un état (à valider / validée) et peut être archivée |
| `modeles_champs` | définition versionnée des champs de chaque type d'élément |
| `enregistrements` | éléments métier génériques (fiches, AIPD, demandes, avis, contrats…). Les champs sont un JSON d'objets `Champ` |
| `versions_enregistrement` | instantanés figés à chaque validation |
| `documents`, `versions_document` | GED : métadonnées et versions de fichiers (empreinte SHA-256, texte extrait) |
| `projets`, `taches` | gestion de projet |
| `liens` | liens entre objets, uniques et lus dans les deux sens |
| `commentaires`, `evenements` | commentaires et journal (créations, modifications avec différences, validations, connexions, exports, téléchargements) |
| `rapports_activite`, `activites_manuelles` | rapport d'activité du DPO |
| `propositions_agents` | propositions des futurs agents, acceptées, corrigées ou refusées par une personne (espace Agents IA). Aucun agent n'y écrit aujourd'hui |
| `questions_agents` | carnet de questions et cas d'usage pour concevoir les futurs agents (l'outil n'y répond pas) |
| `parametres_etablissement` | informations communes saisies par l'équipe (responsable, DPO, droits, autorité de contrôle), reprises avec leur source |
| `observations_revue` | mode revue uniquement |

Les identifiants sont lisibles et préfixés (`ft-0001`, `tch-0012`, `doc-0003`, `rap-0001`).

### Éléments génériques

Un type d'élément est décrit dans `app/core/types.py` (préfixe, rubrique, statuts, formats d'export,
tableau de lignes éventuel, fonctions futures des agents) et ses champs dans un modèle de champs
modifiable par l'administrateur. Ajouter un champ ne demande aucune modification du code.

### Modifications simultanées

Chaque objet porte un numéro de révision. Un enregistrement dont la révision a changé depuis
l'ouverture du formulaire est refusé (« modifié par quelqu'un d'autre ») au lieu d'écraser l'autre saisie.

### Versions

Valider un élément fige un instantané (version n). Une modification ultérieure ouvre la version n+1
en brouillon. Les versions validées restent consultables, comparables et exportables.

## Ergonomie (lot 3)

- Menu : `MENU` dans `app/web/commun.py` (9 rubriques, sous-entrées de la rubrique ouverte) ; `NAVIGATION`
  reste la liste à plat des modules utilisée par le mode revue.
- Accueil : `app/core/a_traiter.py` construit les listes « À traiter » à partir des seules valeurs saisies.
- Sections des fiches : `app/core/sections.py` (proposition à relire ; un champ non listé va dans
  « Autres informations »). Elles servent à la fiche, au formulaire complet et aux assistants.
- Saisie sur place : `POST /elements/{type}/{id}/champ/{cle}`, mêmes règles que le formulaire complet
  (révision, « non applicable » justifié, sources).
- Liens : `GET /liens/suggestions` propose les éléments visibles d'après la recherche plein texte.

## Préparation de la phase 2 (agents)

- Les sources des champs, la nature des documents et l'indicateur « source pour agents » existent déjà.
- L'espace **Agents IA** (`/agents`, `app/core/agents.py`) liste les fonctions prévues (toutes « Non
  développé »), présente les propositions à valider (accepter, corriger, refuser avec motif ; une
  acceptation telle quelle porte l'origine `agent_ia` et garde les sources de la proposition), tient le
  journal de ces décisions et le carnet de questions.
- Politique de confidentialité (`app/core/politique.py`) : la création ou la modification d'une fiche de
  traitement, ou la modification d'un contrat lié à une fiche, marque les politiques concernées
  « à revoir » et crée une tâche de mise à jour (une seule ouverte par politique). Le texte peut être
  reconstruit depuis le registre et les paramètres de l'établissement ; les informations absentes
  restent « [À compléter : …] ». Le signalement disparaît quand une personne marque la politique
  comme revue, la reconstruit ou en valide une version.
- L'API JSON en lecture (`/api/...`) expose les éléments avec les mêmes règles d'accès que l'interface.
- Aucun appel à un service d'IA n'existe dans le code.

## Migrations

Le prototype crée les tables au démarrage. Alembic (outil de migration) sera configuré lors de la
préparation à la production, avant tout chargement de données réelles.
