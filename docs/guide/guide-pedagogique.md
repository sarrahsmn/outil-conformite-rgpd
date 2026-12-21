---
title: "Outil interne de conformité RGPD – Guide pédagogique du prototype"
subtitle: "Comprendre, maîtriser, présenter et faire évoluer le projet"
date: "21 décembre 2026 – état du code : prototype fonctionnel (étape 2)"
lang: fr
---

# Avant de commencer

## À qui s'adresse ce guide

Ce guide est écrit pour la personne qui porte le projet. Il ne suppose aucune connaissance préalable de
Python, des bibliothèques web ou des bases de données. Chaque terme technique est expliqué la première
fois qu'il apparaît, et le glossaire (partie 10.2) les reprend tous.

L'objectif est que tu puisses, sans aide extérieure :

- **comprendre** comment l'application est construite et pourquoi ;
- **expliquer** son fonctionnement à ton tuteur, à la direction ou à la DSI ;
- **défendre** les choix réalisés, avec leurs avantages et leurs limites ;
- **faire évoluer** le code, ou guider la personne qui le fera.

## Comment lire ce guide

| Si tu veux… | Lis d'abord |
| --- | --- |
| présenter le projet en cinq minutes | 10.1 Synthèse |
| comprendre « comment ça marche » | 2 Architecture, puis 5 Données |
| répondre aux questions de la DSI | 7 Sécurité, 8 Agents IA, 10.3 Questions |
| modifier ou ajouter quelque chose | 4 Organisation du code, puis 9 Maintenance |
| vérifier ta compréhension | 10.4 Questionnaire (corrigé dans un fichier séparé) |

## Règle de fiabilité de ce guide

Tout ce qui est écrit ici décrit **le code tel qu'il existe** dans le dépôt
`sarrahsmn/outil-conformite-rgpd` (branche `main`). Chaque explication indique les fichiers concernés
pour que tu puisses vérifier par toi-même. Quand une mesure ou une fonctionnalité est seulement
envisagée, elle est explicitement signalée par l'étiquette **[ENVISAGÉ]**. Ce qui fonctionne
réellement est signalé, quand c'est utile, par **[OPÉRATIONNEL]**.

> **Astuce de lecture du code.** Un chemin comme `app/core/champs.py` se lit depuis le dossier du
> projet. Sur GitHub, il suffit de cliquer sur les dossiers successifs. Sur ton ordinateur, ouvre le
> dossier du projet dans un éditeur comme Visual Studio Code (gratuit) : la recherche globale
> (Ctrl+Maj+F) permet de retrouver n'importe quel nom de fonction cité ici.

<!-- saut de page -->

# 1. Présentation générale du projet

## 1.1 Les objectifs de l'application

L'application est un **outil interne de pilotage de la conformité RGPD** destiné à l'équipe RGPD de
l'établissement. Elle répond à un besoin simple à formuler : aujourd'hui, les informations utiles à la
conformité (registre des traitements, demandes d'exercice de droits, violations, contrats, avis,
audits…) sont dispersées. L'outil les rassemble en un seul endroit, structuré, traçable et exportable.

Ses objectifs, tels qu'ils se traduisent dans le code :

1. **Centraliser** les éléments de conformité dans une base unique.
2. **Structurer** chaque information (valeur, statut, source) pour savoir ce qui est renseigné, ce qui
   manque et d'où vient chaque donnée.
3. **Tracer** toutes les actions (qui a fait quoi, quand) et conserver les versions validées.
4. **Produire** des documents exportables (PDF, Word, Excel, JSON) et un rapport d'activité du DPO.
5. **Préparer** l'arrivée ultérieure d'agents IA hébergés par l'établissement, sans en intégrer aucun
   à ce stade.

Quatre principes guident tout le projet. Tu les retrouveras partout dans le code :

| Principe | Ce que cela veut dire concrètement |
| --- | --- |
| Autonomie | aucun appel à Internet, aucune IA, aucune bibliothèque chargée depuis un site externe |
| Ne rien inventer | un champ vide reste « Non renseigné » ; l'outil ne remplit jamais une valeur tout seul |
| Absence ≠ non-conformité | une information manquante est signalée comme manquante, jamais comme une faute |
| Données fictives | le prototype refuse les données personnelles réelles et marque tout comme fictif |

## 1.2 Le périmètre fonctionnel

« Périmètre fonctionnel » signifie : ce que l'application couvre, et ce qu'elle ne couvre pas.

**Dans le périmètre** : la gestion documentaire de la conformité, le suivi des activités de l'équipe,
la traçabilité et les exports.

**Hors périmètre (volontairement)** :

- aucune évaluation automatique (de conformité, de risque, de nécessité de notifier une violation) ;
- aucun envoi de courriel, de notification ou d'accusé de réception ;
- aucun avis juridique ni clause rédigée par l'outil ;
- aucune connexion à l'annuaire de l'établissement (SSO) ;
- aucun déploiement sur un serveur : l'application tourne sur un seul poste.

## 1.3 Les fonctionnalités actuellement opérationnelles

Toutes les fonctionnalités ci-dessous existent dans le code et sont couvertes par les 188 tests
automatisés (voir `docs/rapport-tests.md`). **[OPÉRATIONNEL]**

| Module | Ce qu'il permet | Adresse dans l'application |
| --- | --- | --- |
| Tableau de bord | indicateurs avec leur formule de calcul, graphiques, tâches en retard | `/` |
| Recherche globale | recherche plein texte dans tous les éléments et documents (Ctrl+K) | `/recherche` |
| Gestion de projet | projets, tâches, checklist, dépendances, jalons ; vues Tableau, Kanban, Calendrier, Gantt, Charge | `/taches`, `/projets` |
| Exercice des droits | registre des demandes, confidentiel par défaut | `/elements/demande` |
| Violations de données | registre interne (art. 33.5), confidentiel par défaut | `/elements/violation` |
| Avis RGPD | sollicitations et avis rédigés par l'équipe | `/elements/avis` |
| Contrats | contrats, analyses contractuelles, bibliothèque de clauses (vide), rédactions | `/contrats` |
| Sensibilisation | campagnes, contenus, quiz | `/elements/campagne_sensibilisation` |
| Audits | questionnaires, campagnes, réponses par service, rapport de campagne | `/audits` |
| Documentation RGPD | fiches de traitement (registre), AIPD, politiques, mentions, dossiers de contrôle | `/documentation` |
| Générateur de mentions | trame d'information art. 13/14 à partir de six questions | `/generateur` |
| Rapport d'activité du DPO | consolidation, éditeur, indicateurs, validation figée, exports, archivage | `/rapports` |
| Documents (GED) | import contrôlé, versions, extraction de texte, recherche | `/documents` |
| Référentiels | listes communes (services, bases légales…), sources, validation | `/referentiels` |
| Administration | comptes, modèles de champs, journal, sauvegarde JSON | `/admin` |
| Revue du prototype | observations du tuteur pendant l'atelier (temporaire) | `/revue` |

## 1.4 Les fonctionnalités prévues ultérieurement

Rien de ce qui suit n'est développé. **[ENVISAGÉ]**

- **Agents IA internes** (étape 6) : les boutons existent déjà dans les fiches, mais ils sont grisés
  avec la mention « Prévu en phase 2 ». Exemples visibles dans `app/core/types.py` (paramètre
  `fonctions_agent`) : « Construire la fiche depuis la documentation », « Qualifier la demande »,
  « Analyser le contrat », « Proposer un projet d'avis ».
- **Préparation à la production avec la DSI** (étape 5) : authentification de l'établissement (SSO),
  HTTPS, base PostgreSQL, migrations, sauvegardes automatiques, antivirus (détail en partie 7.3).
- **Ajustements métier** (étapes 3 et 4) : validation des modèles de champs, des référentiels et des
  statuts par le DPO ; ajouts issus de l'atelier avec le tuteur.
- **Import de données** : il n'existe aujourd'hui que des exports et une sauvegarde JSON.
- **Reconnaissance de texte (OCR)** pour les PDF scannés et les images.
- **Modèle de mise en page de l'établissement** pour les exports Word (`gabarits/modele.docx`).

<!-- saut de page -->

# 2. Architecture de l'application

## 2.1 Qu'est-ce qu'une « architecture » ?

L'architecture d'une application, c'est la façon dont elle est découpée en morceaux et dont ces morceaux
communiquent. Une bonne comparaison est celle d'un restaurant :

- la **salle** est ce que voit le client : c'est le **frontend** (l'interface dans le navigateur) ;
- la **cuisine** prépare les plats selon des règles : c'est le **backend** (le programme Python) ;
- la **réserve** conserve les ingrédients : c'est le **stockage** (la base de données et les fichiers).

Le serveur (la personne qui prend la commande) fait le lien entre la salle et la cuisine : c'est le
protocole **HTTP**, le langage commun des navigateurs et des serveurs web.

## 2.2 Les trois composantes

![Architecture générale](images/01-architecture.png)

### Le frontend (ce qui s'affiche dans le navigateur)

Le frontend est l'ensemble des pages que tu vois dans Chrome, Edge ou Firefox. Il est composé de :

- **HTML** : la structure de la page (titres, tableaux, formulaires). Ici, le HTML n'est pas écrit à la
  main page par page : il est **fabriqué par le serveur** à partir de gabarits (voir Jinja2, partie 3).
- **CSS** : la mise en forme (couleurs, marges, disposition). Un seul fichier : `app/static/css/app.css`.
- **JavaScript** : les comportements dynamiques dans le navigateur (glisser une carte du Kanban,
  afficher un graphique, ouvrir le panneau d'observation). Fichiers : `app/static/js/`.
- **Bibliothèques JavaScript** prêtes à l'emploi, copiées dans le projet : `app/static/vendor/`.

Choix important : l'interface est **rendue côté serveur**. Le navigateur reçoit des pages HTML
complètes. Il n'y a pas d'application JavaScript lourde (comme React ou Angular). Cela rend le
projet plus simple à comprendre et à maintenir.

### Le backend (le programme Python)

Le backend est le programme qui tourne sur l'ordinateur et qui :

1. reçoit les demandes du navigateur ;
2. vérifie qui fait la demande et s'il en a le droit ;
3. applique les règles métier (statut d'un champ, versions, confidentialité…) ;
4. lit ou écrit dans la base de données ;
5. renvoie une page HTML, un fichier exporté ou des données JSON.

Il est organisé en couches :

| Couche | Rôle | Fichiers |
| --- | --- | --- |
| Lancement | démarre le serveur web uvicorn | `app/__main__.py` |
| Configuration | lit les paramètres (environnement, port…) | `app/config.py` |
| Application | assemble tout, ajoute les protections | `app/main.py` |
| Routes (« contrôleurs ») | une adresse = une fonction ; un fichier par module | `app/web/*.py` |
| Logique métier | les règles, indépendantes du web | `app/core/*.py` |
| Modèle de données | la description des tables | `app/models.py` |
| Gabarits | les pages HTML à compléter | `app/templates/` |

Pourquoi séparer **routes** (`app/web`) et **logique métier** (`app/core`) ? Parce que les règles (par
exemple « un champ vide a le statut manquant ») ne doivent pas dépendre de la façon dont on les
appelle. Les mêmes règles servent à l'interface, aux exports, à l'API et, demain, aux agents.

### Le stockage

Tout est rangé dans un dossier par environnement : `instance/<env>/` (par exemple `instance/demo/`).

| Élément | Emplacement | Contenu |
| --- | --- | --- |
| Base de données | `instance/<env>/outil_rgpd.sqlite` | toutes les tables (éléments, tâches, journal…) |
| Fichiers déposés | `instance/<env>/fichiers/` | les documents importés, sous un nom aléatoire |
| Clé de session | `instance/<env>/secret_key` | clé secrète générée au premier lancement |

Le dossier `instance/` est **exclu du dépôt GitHub** (fichier `.gitignore`) : aucune donnée ni aucun
secret ne part sur GitHub.

## 2.3 Comment les composants communiquent

La communication suit toujours le même cycle **requête → traitement → réponse** :

1. Tu cliques ou tu valides un formulaire : le navigateur envoie une **requête HTTP** à l'adresse
   `http://127.0.0.1:8000/...`. `127.0.0.1` désigne **ton propre ordinateur** : rien ne sort sur le
   réseau.
2. **uvicorn** reçoit la requête et la confie à **FastAPI**.
3. FastAPI trouve la fonction associée à l'adresse (la « route »), après avoir appliqué les contrôles
   de sécurité.
4. La fonction appelle la logique métier (`app/core`), qui utilise **SQLAlchemy** pour parler à
   **SQLite**.
5. La réponse repart : une page HTML (fabriquée avec **Jinja2**), un fichier, ou du JSON.

Il existe deux types de requêtes à connaître :

- **GET** : « donne-moi quelque chose » (afficher une page, télécharger un export). Ne modifie rien.
- **POST** : « fais quelque chose » (créer, modifier, valider, archiver). Toujours protégé par un
  jeton anti-CSRF (voir partie 7).

## 2.4 Exemple détaillé : enregistrer une fiche de traitement

![Parcours d'une requête](images/02-requete.png)

Ce schéma montre que chaque modification passe par **cinq contrôles successifs** (jeton, connexion,
droits, validité des valeurs, révision) avant d'écrire en base. C'est cette chaîne qui garantit à la
fois la sécurité et la qualité des données.

## 2.5 Un cas particulier : les échanges JavaScript

Quelques actions se font sans recharger la page, par un appel JavaScript (`fetch`) :

- déplacer une carte dans le **Kanban** : `POST /taches/{id}/statut` (fichier `app/static/js/vues.js`) ;
- déplacer une barre dans le **Gantt** : `POST /taches/{id}/dates` (même fichier) ;
- déposer une **observation** de revue : `POST /revue/observations` (`app/static/js/revue.js`).

Le serveur répond alors en JSON (`{"ok": true, "revision": 5}`) au lieu d'une page HTML. Le jeton
anti-CSRF est envoyé dans l'en-tête `X-CSRF-Token`.

<!-- saut de page -->

# 3. Technologies utilisées

Pour chaque technologie : ce que c'est, à quoi elle sert, pourquoi elle a été choisie, où elle
intervient, les alternatives, ses avantages et ses limites. Les versions exactes sont dans
`requirements.txt`.

## 3.1 Python (langage de programmation)

- **Ce que c'est** : un langage de programmation généraliste, très lisible, très utilisé dans
  l'administration, la science des données et l'intelligence artificielle.
- **À quoi il sert ici** : tout le backend est écrit en Python.
- **Pourquoi** : lisibilité (important pour un projet qui doit être repris), richesse des bibliothèques
  pour les exports bureautiques (PDF, Word, Excel) et **cohérence avec la phase 6** : la quasi-totalité
  des outils d'IA s'utilisent en Python.
- **Où** : tous les fichiers `.py`. Version requise : 3.11 ou plus récente (testé avec 3.13).
- **Alternatives** : Java, C#/.NET, PHP, JavaScript (Node.js).
- **Avantages** : simple à lire, écosystème immense, adapté à l'IA.
- **Limites** : plus lent que Java ou C# pour des calculs intensifs (sans importance ici) ; la DSI doit
  accepter de maintenir un environnement Python.

## 3.2 FastAPI et Starlette (framework web)

- **Ce que c'est** : un *framework* est une boîte à outils qui fournit la structure d'une application.
  FastAPI est un framework web Python ; il s'appuie sur **Starlette**, qui gère les mécanismes de bas
  niveau (sessions, fichiers statiques, middlewares).
- **À quoi il sert** : associer chaque adresse à une fonction Python (`@router.get("/documents")`),
  lire les formulaires, gérer les erreurs, produire du JSON.
- **Pourquoi** : moderne, bien documenté, rapide, et il fournit naturellement une **API JSON** (utile
  pour les futurs agents). Il permet aussi d'injecter des contrôles communs à toutes les routes
  (`Depends(utilisateur_courant)`, `verifier_csrf`).
- **Où** : `app/main.py` (assemblage), `app/web/*.py` (routes), `app/revue/routes.py`.
- **Alternatives** : Django (plus complet, plus lourd), Flask (plus minimaliste).
- **Avantages** : code court et explicite ; contrôles réutilisables ; documentation OpenAPI générée
  automatiquement (disponible en JSON sur `/api/openapi.json`).
- **Limites** : moins de fonctions « clés en main » que Django (pas d'interface d'administration ni de
  migrations intégrées). La documentation interactive Swagger est **désactivée** volontairement car
  elle chargerait des fichiers depuis Internet.

## 3.3 uvicorn (serveur web)

- **Ce que c'est** : le programme qui « écoute » sur un port réseau et transmet les requêtes à FastAPI.
- **Pourquoi** : c'est le serveur recommandé pour FastAPI.
- **Où** : `app/__main__.py`, lancé par `python -m app`. Il écoute sur `127.0.0.1:8000` par défaut.
- **Alternatives** : Hypercorn, Gunicorn (avec des workers uvicorn) en production.
- **Avantages** : léger, démarrage instantané.
- **Limites** : en production, il faudra le placer derrière un serveur frontal (par exemple Nginx)
  gérant le HTTPS. **[ENVISAGÉ]**

## 3.4 Jinja2 (gabarits HTML)

- **Ce que c'est** : un moteur de *gabarits* (templates). Un gabarit est une page HTML « à trous » que
  le serveur complète avec les données : `<h1>{{ obj.intitule }}</h1>`.
- **Pourquoi** : permet de produire toutes les pages côté serveur, sans framework JavaScript. Il
  **échappe automatiquement** les caractères dangereux (protection contre l'injection de code).
- **Où** : `app/templates/` ; configuration et filtres (`date`, `nl2br`) dans `app/web/commun.py`.
  `base.html` est la page « mère » (menu, bandeau, scripts) dont héritent toutes les autres.
  `partials/macros.html` contient des morceaux réutilisables (boutons d'agents grisés, etc.).
- **Alternatives** : une application JavaScript (React, Vue, Angular) qui appellerait une API.
- **Avantages** : simple, sûr par défaut, une seule technologie à maîtriser côté serveur.
- **Limites** : interface moins « fluide » qu'une application JavaScript ; chaque action recharge la page.

## 3.5 SQLite (base de données)

- **Ce que c'est** : une base de données **relationnelle** (des tables avec des lignes et des colonnes,
  liées entre elles) contenue dans **un seul fichier**. Pas de serveur à installer.
- **Pourquoi** : c'est le choix que tu as validé (« SQLite + export JSON »). Pour un prototype sur un
  poste, c'est le plus simple : rien à installer, rien à configurer, sauvegarde = copie du fichier.
- **Où** : `app/db.py` (connexion), `instance/<env>/outil_rgpd.sqlite` (le fichier).
  Deux options activées : le mode **WAL** (écritures plus sûres en cas de coupure) et les **clés
  étrangères** (empêchent de rattacher une ligne à un élément qui n'existe pas).
- **FTS5** : extension de SQLite pour la **recherche plein texte**. La table virtuelle `recherche`
  indexe titres et contenus ; l'option `remove_diacritics` permet de trouver « securite » en tapant
  sans accent.
- **Alternatives** : PostgreSQL (conseillé pour la production), MySQL/MariaDB, SQL Server.
- **Avantages** : zéro installation, rapide, fiable, fichier facile à sauvegarder.
- **Limites** : pas adaptée à de nombreux utilisateurs simultanés sur un réseau ; pas de gestion fine
  des droits au niveau de la base. D'où la recommandation PostgreSQL pour la production. **[ENVISAGÉ]**

## 3.6 SQLAlchemy (accès à la base)

- **Ce que c'est** : un **ORM** (*Object-Relational Mapping*). Il permet de manipuler les tables comme
  des objets Python : `db.get(Tache, "tch-0001")` plutôt qu'une requête SQL écrite à la main.
- **Pourquoi** : code plus lisible, protection contre les injections SQL, et surtout **portabilité** :
  passer de SQLite à PostgreSQL ne demandera d'adapter que quelques points précis (la recherche FTS5
  et quelques filtres sur des colonnes JSON).
- **Où** : `app/models.py` (description des tables), `app/db.py`, et toutes les requêtes du projet.
- **Alternatives** : SQL écrit à la main, l'ORM de Django, Peewee.
- **Avantages** : standard du monde Python, très documenté.
- **Limites** : il faut comprendre la notion de *session* (voir glossaire) ; les migrations de schéma
  nécessitent un outil complémentaire (Alembic), pas encore configuré. **[ENVISAGÉ]**

## 3.7 argon2-cffi (mots de passe)

- **Ce que c'est** : une bibliothèque qui transforme un mot de passe en **empreinte** (*hash*)
  irréversible avec l'algorithme Argon2, recommandé par l'ANSSI et l'OWASP.
- **Pourquoi** : on ne stocke jamais un mot de passe en clair. À la connexion, on recalcule et on compare.
- **Où** : `app/core/securite.py` (fonctions `hacher` et `verifier`).
- **Alternatives** : bcrypt, scrypt, PBKDF2.
- **Limites** : sans objet dans le prototype ; avec le SSO, les mots de passe locaux pourraient
  disparaître.

## 3.8 Sessions et itsdangerous

- **Ce que c'est** : une *session* permet au serveur de se souvenir que tu es connecté. Ici, la session
  est stockée dans un **cookie signé** (`outil_rgpd`) grâce à la bibliothèque **itsdangerous** : le
  navigateur conserve le cookie, mais ne peut pas le modifier sans invalider la signature.
- **Où** : `app/main.py` (`SessionMiddleware`), clé dans `instance/<env>/secret_key`.
- **Limite à connaître** : le cookie est **signé, pas chiffré** : son contenu (ton identifiant interne
  et le jeton CSRF) est lisible par quelqu'un qui aurait accès au navigateur. Il ne contient aucune
  donnée métier.

## 3.9 Bibliothèques d'export : ReportLab, python-docx, openpyxl

| Bibliothèque | Produit | Où | Alternative |
| --- | --- | --- | --- |
| ReportLab | PDF | `vers_pdf` dans `app/core/exports.py` | WeasyPrint (HTML vers PDF) |
| python-docx | Word (.docx) | `vers_docx` | docxtpl (gabarits Word) |
| openpyxl | Excel (.xlsx) | `vers_xlsx` | XlsxWriter |

- **Pourquoi celles-ci** : bibliothèques Python pures, sans service externe ni logiciel bureautique à
  installer, largement utilisées.
- **Avantages** : génèrent des fichiers natifs ; aucun appel extérieur.
- **Limites** : la mise en page est construite par code (sobre, sans charte graphique) ; les graphiques
  ne sont pas exportés (seulement les tableaux de valeurs). L'ouverture des fichiers produits dans
  Microsoft Office n'a pas été testée (voir `docs/rapport-tests.md`).

## 3.10 pypdf et extraction de texte

- **Ce que c'est** : pypdf lit le texte des PDF. python-docx et openpyxl servent aussi à **lire** les
  fichiers Word et Excel importés. Les autres formats (texte, Markdown, ODT, courriel `.eml`) sont lus
  avec les outils standards de Python.
- **Pourquoi** : rendre les documents de la GED **cherchables** et, plus tard, exploitables par les agents.
- **Où** : `extraire_texte` dans `app/core/fichiers.py`.
- **Limites** : pas d'OCR : un PDF scanné ou une image n'a pas de texte indexé (la fiche du document
  l'indique : « Non extractible »).

## 3.11 Bibliothèques JavaScript (servies localement)

Toutes sont copiées dans `app/static/vendor/` avec leur licence. **Aucune n'est chargée depuis
Internet** (pas de CDN, c'est-à-dire de serveur externe de distribution).

| Bibliothèque | Rôle | Utilisée dans | Licence |
| --- | --- | --- | --- |
| Chart.js | graphiques (barres, anneaux) | tableau de bord, rapport (`graphiques.js`) | MIT |
| SortableJS | glisser-déposer | Kanban (`vues.js`) | MIT |
| FullCalendar | calendrier mensuel / hebdomadaire | vue Calendrier (`vues.js`) | MIT |
| Frappe Gantt | diagramme de Gantt | vue Gantt (`vues.js`) | MIT |
| htmx | interactions sans rechargement | chargée dans `base.html` | 0BSD |

> **Point d'honnêteté sur htmx.** htmx est chargée et configurée (le jeton CSRF est ajouté à ses
> requêtes, et le serveur sait lui répondre), mais **aucune page ne l'utilise réellement aujourd'hui**.
> Elle a été prévue pour des améliorations futures. Elle peut être retirée sans effet si la DSI
> préfère réduire le nombre de bibliothèques.

- **Alternatives** : bibliothèques payantes (DHTMLX Gantt), ou un framework JavaScript complet.
- **Avantages** : licences libres et permissives ; fonctionnent hors ligne.
- **Limites** : mises à jour de sécurité à suivre manuellement (pas de gestionnaire de paquets côté
  navigateur).

## 3.12 pytest (tests automatisés)

- **Ce que c'est** : un outil qui exécute des scénarios de vérification écrits en Python.
- **Où** : dossier `tests/` (10 fichiers, 188 tests). `tests/conftest.py` prépare une base et un
  dossier de fichiers **temporaires** : les tests ne touchent jamais tes données.
- **Pourquoi** : vérifier en une commande que rien n'est cassé après une modification.
- **Compléments** : `httpx` (simule un navigateur), `jsonschema` (vérifie les formats JSON).
  Installés via `requirements-dev.txt`.

## 3.13 JSON et JSON Schema

- **JSON** est un format texte d'échange de données, lisible par l'humain et par toutes les machines :
  `{"valeur": "Texte", "statut": "renseigne"}`.
- **JSON Schema** décrit formellement la forme attendue d'un JSON. Les schémas du projet sont dans
  `schemas/` et les tests vérifient que les exports les respectent.
- **Pourquoi** : c'est le format naturel pour les échanges avec d'autres outils et avec les futurs agents.

<!-- saut de page -->

# 4. Organisation du code source

## 4.1 L'arborescence

```text
outil-conformite-rgpd/
├── app/                      Le programme
│   ├── __main__.py           Lancement : python -m app
│   ├── config.py             Paramètres (APP_ENV, port, dossiers)
│   ├── db.py                 Connexion SQLite, tables, index de recherche
│   ├── main.py               Assemblage : sécurité, sessions, inclusion des modules
│   ├── models.py             Description de toutes les tables
│   ├── core/                 Logique métier (aucune notion de page web)
│   │   ├── champs.py         L'objet Champ et ses règles (valeur, statut, sources)
│   │   ├── types.py          Les 15 types d'éléments métier
│   │   ├── enregistrements.py  Créer, saisir, versionner, exporter
│   │   ├── services.py       Identifiants, journal, liens, recherche
│   │   ├── securite.py       Mots de passe, rôles, confidentialité, CSRF
│   │   ├── fichiers.py       Contrôle, stockage et lecture des fichiers déposés
│   │   ├── ged.py            Versions de documents, archivage des documents produits
│   │   ├── exports.py        PDF, Word, Excel, JSON
│   │   ├── indicateurs.py    Indicateurs du tableau de bord
│   │   ├── rapport.py        Rapport d'activité du DPO
│   │   └── generateur.py     Générateur de mentions (règles en JSON)
│   ├── web/                  Routes (une page = une fonction), par module
│   ├── revue/                Mode revue du prototype (indépendant, retirable)
│   ├── seed/                 Référentiels, modèles de champs, règles initiales
│   ├── templates/            Gabarits HTML (Jinja2), un dossier par module
│   └── static/               CSS, JavaScript, bibliothèques locales (vendor/)
├── scripts/donnees_demo.py   Jeu de données fictives « [FICTIF] »
├── schemas/                  Schémas JSON des formats d'échange
├── tests/                    Tests automatisés (pytest)
├── docs/                     Documentation (dont ce guide)
├── gabarits/                 Emplacement prévu pour un modèle Word de l'établissement
├── instance/                 (créé au lancement, exclu de Git) base, fichiers, clé
├── requirements.txt          Bibliothèques nécessaires
├── requirements-dev.txt      Bibliothèques pour les tests
├── .env.example              Exemple de paramètres
└── README.md                 Présentation courte et installation
```

## 4.2 Le rôle des fichiers web (routes)

| Fichier | Adresses gérées | Module |
| --- | --- | --- |
| `app/web/auth.py` | `/connexion`, `/deconnexion`, `/installation` | Connexion, premier compte |
| `app/web/tableau.py` | `/`, `/recherche` | Tableau de bord, recherche |
| `app/web/elements.py` | `/elements/...`, `/documentation`, `/contrats`, `/liens/...` | Tous les éléments génériques |
| `app/web/documents.py` | `/documents/...` | GED |
| `app/web/dossiers.py` | `/dossiers/...` | Dossiers de contrôle |
| `app/web/projets.py` | `/taches/...`, `/projets/...` | Gestion de projet |
| `app/web/audits.py` | `/audits/...` | Campagnes et réponses d'audit |
| `app/web/generateur.py` | `/generateur/...` | Générateur de mentions |
| `app/web/rapports.py` | `/rapports/...` | Rapport d'activité du DPO |
| `app/web/referentiels.py` | `/referentiels/...` | Référentiels |
| `app/web/admin.py` | `/admin/...`, `/compte` | Administration, compte personnel |
| `app/web/api.py` | `/api/...` | API JSON en lecture seule |
| `app/web/commun.py` | (outils partagés) | Menu, gabarits, fonctions utilitaires |
| `app/revue/routes.py` | `/revue/...` | Mode revue |

## 4.3 Le mécanisme central : un moteur générique d'éléments

C'est **l'idée la plus importante du code**. Au lieu d'écrire un programme différent pour les fiches de
traitement, les AIPD, les demandes, les avis, les contrats, etc., le projet utilise **un seul moteur**
qui fonctionne pour tous ces types. Trois ingrédients :

1. **Le type** (`app/core/types.py`) : une description courte : préfixe d'identifiant (`ft`, `dem`,
   `vio`…), rubrique du menu, référentiel de statuts, formats d'export, tableau de lignes éventuel,
   boutons d'agents prévus, confidentialité par défaut.
2. **Le modèle de champs** (table `modeles_champs`, valeurs initiales dans
   `app/seed/donnees_initiales.py`) : la liste des champs du formulaire. **L'administrateur peut le
   modifier dans l'interface** (Administration → Modèles de champs), sans toucher au code.
3. **L'élément** (table `enregistrements`) : une fiche concrète, dont les valeurs sont rangées dans la
   colonne `champs` sous forme de JSON.

Conséquence pratique : **ajouter un champ à la fiche de traitement ne demande aucune programmation**,
et **ajouter un nouveau type d'élément demande environ dix lignes** (voir 9.5).

Les 15 types existants : fiche de traitement, AIPD, politique de confidentialité, mention
d'information, demande d'exercice de droits, violation, avis, contrat, analyse contractuelle, clause
type, rédaction de clauses, campagne de sensibilisation, contenu de sensibilisation, questionnaire,
campagne d'audit. Deux types supplémentaires sont gérés par leurs propres pages : `reponse_audit`
(réponses d'un service) et `dossier_controle`.

## 4.4 Quel fichier modifier selon l'évolution souhaitée

| Je veux… | Où intervenir | Code à écrire ? |
| --- | --- | --- |
| ajouter, renommer ou retirer un champ d'un formulaire | Administration → Modèles de champs | non |
| ajouter une valeur à une liste (service, finalité…) | Référentiels | non |
| changer les statuts possibles des demandes | Référentiels → « Statuts de suivi des demandes » | non |
| modifier les modèles de champs **livrés au départ** | `app/seed/donnees_initiales.py` (seulement pour une nouvelle installation) | oui, simple |
| modifier une règle du générateur de mentions | `app/seed/generateur_mentions.json` puis redémarrer | non (JSON) |
| changer un texte ou la disposition d'une page | `app/templates/<module>/...html` | HTML |
| changer les couleurs, les marges | `app/static/css/app.css` | CSS |
| ajouter un type d'élément | `app/core/types.py` + modèle dans `donnees_initiales.py` + menu dans `app/web/commun.py` | oui (voir 9.5) |
| ajouter un indicateur du tableau de bord | `app/core/indicateurs.py` | oui |
| modifier un indicateur du rapport du DPO | `app/core/rapport.py` + `docs/rapport-activite.md` | oui |
| changer la présentation des exports | `app/core/exports.py` (ou déposer `gabarits/modele.docx` pour Word) | oui |
| ajouter un format de fichier accepté dans la GED | `TYPES_AUTORISES` et `_signature_valide` dans `app/core/fichiers.py` | oui |
| modifier les rôles et les droits | `app/core/securite.py` | oui, avec prudence |
| ajouter un paramètre (variable d'environnement) | `app/config.py` et `.env.example` | oui |
| retirer le mode revue | voir README, section « Mode revue » | suppression |

## 4.5 Comment les modules sont reliés

Les modules ne s'appellent pas directement entre eux. Ils partagent des **services communs** :

- **Identifiants** (`nouvel_id` dans `services.py`) : chaque objet reçoit un identifiant lisible et
  unique : `ft-0001`, `tch-0012`, `doc-0003`, `rap-0001`.
- **Liens** (`lier`, `liens_de`) : la table `liens` relie deux objets quelconques (une tâche et un avis,
  une AIPD et une fiche de traitement, un document et un rapport). Un lien est **unique** et **lu dans
  les deux sens** : il apparaît sur les deux fiches.
- **Journal** (`journaliser`) : toute action importante écrit un événement dans la table `evenements`.
  C'est ce journal que le **rapport d'activité du DPO** consolide.
- **Recherche** (`indexer`, `rechercher`) : chaque module alimente le même index plein texte.
- **Référentiels** (`entrees`, `libelle_entree`) : les listes partagées (services, bases légales…)
  servent à tous les modules.
- **Exports** (`exporter`) : tous les modules produisent leurs fichiers par la même fonction.
- **Sécurité** (`utilisateur_courant`, `filtre_visibilite`, `exiger_ecriture`) : les mêmes contrôles
  partout.

Exemple concret de chaîne entre modules : une **tâche** « Relire avec le DPO » est **liée** à une
**fiche de traitement** ; la fiche cite comme **source** un **document de la GED** ; chaque
modification est **journalisée** ; le **rapport d'activité** compte la fiche comme une activité de la
catégorie « Registre des traitements » ; le **tableau de bord** compte ses champs manquants.

<!-- saut de page -->

# 5. Fonctionnement des données

![Structure d'une information](images/03-donnees.png)

## 5.1 Comment les informations sont collectées

Il n'existe que **trois voies d'entrée** des données, toutes humaines ou fondées sur des règles
explicites :

1. **La saisie dans un formulaire** (cas général) : fiches, tâches, réponses d'audit, textes du rapport.
2. **L'import d'un fichier dans la GED** : le fichier est conservé et son texte extrait pour la recherche.
3. **Le générateur de mentions** : il assemble une trame à partir de six réponses et de règles écrites
   dans un fichier JSON. Le résultat est marqué `origine: generateur_regles`.

Ce qui **n'existe pas** : aucune donnée n'est importée automatiquement, déduite, devinée ou complétée.
À la création d'un élément, **tous ses champs sont vides** (statut « manquant »). C'est volontaire et
vérifié par un test (`tests/test_champs.py`).

## 5.2 Comment elles sont validées

La validation se fait **côté serveur** (dans Python), jamais seulement dans le navigateur, car une
vérification faite dans le navigateur peut être contournée.

| Contrôle | Exemple de message | Où |
| --- | --- | --- |
| Type de valeur | « Date de réception » doit être une date valide | `lire_valeur` dans `app/core/enregistrements.py` |
| Nombre | « Durée » doit être un nombre (la virgule est acceptée) | idem |
| Non applicable justifié | une justification est exigée pour « non applicable » | `lire_champs` |
| Liste de valeurs | « Statut inconnu » si la valeur n'existe pas dans le référentiel | ex. `app/web/projets.py` |
| Dates cohérentes | « Dates invalides » si début > fin | `changer_dates` dans `projets.py` |
| URL | doit commencer par `https://` ou `http://` | `_lire_meta` dans `documents.py` |
| Fichier | extension autorisée, signature réelle, taille maximale | `controler` dans `app/core/fichiers.py` |
| Révision | refus si quelqu'un a modifié entre-temps | `verifier_revision` |

Ensuite, **chaque champ est normalisé** par la fonction `normaliser` (`app/core/champs.py`) :

- valeur vide → statut `manquant` ;
- valeur présente → statut `renseigne` ;
- « non applicable » coché avec justification → statut `non_applicable`, valeur effacée.

Le statut **découle toujours de la valeur** : il est impossible d'avoir un champ « renseigné » vide.

## 5.3 Comment elles sont structurées

### L'objet Champ

Chaque information métier est un petit objet JSON, le **Champ** (schéma formel : `schemas/champ.schema.json`).
Exemple fictif tiré d'une fiche de traitement :

```json
{
  "valeur": "Envoi d'une lettre d'information aux contacts [FICTIF]",
  "statut": "renseigne",
  "justification": null,
  "origine": "saisie_humaine",
  "sources": [
    {"type": "document", "ref_id": "doc-0003", "localisation": "p. 4",
     "ajoute_le": "2026-12-21T10:00:00"},
    {"type": "saisie_directe", "ref_id": null, "extrait": "Entretien avec le service [FICTIF]",
     "localisation": null, "ajoute_le": "2026-12-21T10:05:00"}
  ]
}
```

Et un champ non applicable :

```json
{"valeur": null, "statut": "non_applicable",
 "justification": "Aucun transfert hors UE pour ce traitement [FICTIF]",
 "origine": "saisie_humaine", "sources": []}
```

Pourquoi cette structure ? Elle traduit directement tes exigences :

| Exigence | Traduction dans le Champ |
| --- | --- |
| Distinguer absent et renseigné | `statut` : `manquant` / `renseigne` |
| Ne pas confondre absence et non-conformité | `manquant` signifie « pas encore saisi », rien de plus |
| Conserver la provenance | `sources` (document + page, ou note de saisie) |
| Savoir qui ou quoi a produit l'information | `origine` |
| Justifier une exclusion | `justification` obligatoire pour `non_applicable` |

### Les tables principales

Une **table** est comme une feuille Excel : chaque ligne est un objet, chaque colonne une propriété.
Toutes sont décrites dans `app/models.py`.

| Table | Contient | Exemple d'identifiant |
| --- | --- | --- |
| `utilisateurs` | comptes locaux, rôle, empreinte du mot de passe | `usr-0001` |
| `referentiels`, `entrees_referentiel` | listes communes, avec source et état « à valider » | `basleg-...` |
| `modeles_champs` | définition versionnée des formulaires | `mod-fiche_traitement` |
| `enregistrements` | tous les éléments métier (colonne `champs` en JSON) | `ft-0001`, `dem-0002` |
| `versions_enregistrement` | instantanés figés à chaque validation | (numéro 1, 2…) |
| `documents`, `versions_document` | GED : métadonnées et versions de fichiers | `doc-0003` |
| `projets`, `taches` | gestion de projet | `prj-0001`, `tch-0004` |
| `liens` | liens entre deux objets | — |
| `commentaires`, `evenements` | commentaires et journal | — |
| `rapports_activite`, `activites_manuelles` | rapport du DPO | `rap-0001`, `act-0001` |
| `propositions_agents` | **réservée aux agents (vide)** | — |
| `observations_revue` | mode revue uniquement | (numéro) |
| `recherche` | index plein texte FTS5 | — |

Les colonnes communes à presque toutes les tables ont un rôle précis :

- `confidentialite` (`interne` ou `confidentiel`) et `acces_ids` : qui peut voir ;
- `revision` : compteur qui augmente à chaque modification (contrôle des modifications simultanées) ;
- `archive` : un objet n'est **jamais supprimé**, il est archivé ;
- `donnees_fictives` : vrai pour tout ce qui est créé hors production ;
- `cree_le`, `cree_par`, `modifie_le`, `modifie_par` : traçabilité.

## 5.4 Où elles sont stockées

| Donnée | Emplacement physique |
| --- | --- |
| Éléments, tâches, projets, référentiels, journal, rapports, observations | `instance/<env>/outil_rgpd.sqlite` |
| Fichiers importés (et PDF archivés des rapports) | `instance/<env>/fichiers/<nom aléatoire>.pdf` |
| Texte extrait des fichiers | dans la base (`versions_document.texte_extrait`) |
| Règles du générateur | `app/seed/generateur_mentions.json` (dans le code) |
| Modèles et référentiels **de départ** | `app/seed/donnees_initiales.py` (copiés en base au premier lancement) |

Sur ton poste Windows, avec `APP_ENV=demo` :
`C:\Users\osmanisarr\OneDrive - Efrei\Bureau\outil-conformite-rgpd\instance\demo\`.

> **Attention OneDrive.** Le projet est dans un dossier synchronisé par OneDrive. La base SQLite y est
> donc copiée dans le nuage de l'établissement. Avec des données fictives, ce n'est pas un problème ;
> mais une base SQLite modifiée pendant une synchronisation peut être endommagée. Pour travailler
> sereinement, tu peux déplacer le projet dans un dossier non synchronisé (par exemple `C:\dev\`).

## 5.5 Comment elles sont retrouvées et modifiées

**Retrouver** :

- **Listes filtrables** : chaque module propose des filtres (statut, archives, tri). Exemple :
  `/elements/demande?statut=...`.
- **Recherche globale** (`/recherche`, raccourci Ctrl+K) : interroge la table FTS5. Chaque mot est
  cherché comme début de mot, les accents sont ignorés, les résultats sont classés par pertinence
  (algorithme BM25). Code : `rechercher` dans `app/core/services.py`.
- **Fiches liées** : chaque fiche affiche ses liens, ses commentaires et son historique.
- **API JSON** (`/api/elements/fiche_traitement`) : pour un autre programme.

Dans toutes ces voies, les éléments confidentiels sont **filtrés dans la requête SQL elle-même**
(`filtre_visibilite`), pas seulement masqués à l'affichage.

**Modifier** (fonction `mettre_a_jour` dans `app/core/enregistrements.py`) :

1. l'état « avant » est mémorisé ;
2. les nouvelles valeurs sont appliquées ;
3. les **différences** sont calculées et inscrites au journal (champ, avant, après) ;
4. si l'élément était **validé**, il repasse en **brouillon** et son numéro de **version augmente** ;
5. la révision augmente, l'index de recherche est mis à jour.

**Les versions** : « Valider » fige un instantané complet (table `versions_enregistrement`). Les versions
validées restent consultables, comparables avec l'état actuel (page de la version) et exportables.

**Exemple fictif de cycle de vie** :

| Étape | version | état | Ce qui se passe |
| --- | --- | --- | --- |
| Création de `ft-0001` | 1 | brouillon | 16 champs « manquant » |
| Saisie de 10 champs | 1 | brouillon | journal : 10 différences |
| Clic sur « Valider » | 1 | validé | instantané v1 figé |
| Modification d'un champ | 2 | brouillon | v1 reste consultable |
| Nouvelle validation | 2 | validé | instantané v2 ; comparaison v1/v2 possible |

## 5.6 Comment les documents sont générés et exportés

![Exports](images/04-exports.png)

Le principe est celui d'une **représentation intermédiaire unique** (`app/core/exports.py`) : on
décrit d'abord le contenu (titre, métadonnées, sections, tableaux), puis quatre fonctions le
traduisent dans chaque format. Avantages : le contenu est identique d'un format à l'autre, et un champ
manquant est imprimé « Non renseigné » partout.

Chaque export porte en pied de page la date, la version et, hors production, la mention
**« PROTOTYPE – DONNÉES FICTIVES »**.

| Ce qui est exporté | Formats | Route |
| --- | --- | --- |
| Un élément (ou une version validée) | PDF, Word, JSON (+ Excel si tableau) | `/elements/{type}/{id}/export/{fmt}` |
| Un registre complet | selon le type (PDF, Word, Excel, JSON) | `/elements/{type}/registre/{fmt}` |
| Un rapport de campagne d'audit | PDF, Word, Excel, JSON | `/audits/campagnes/{id}/rapport/{fmt}` |
| Un rapport d'activité du DPO | PDF, Word, Excel (indicateurs), JSON | `/rapports/{id}/export/{fmt}` |
| Un dossier de contrôle | archive ZIP | `/dossiers/{id}/zip` |
| Les référentiels | JSON | `/referentiels/export.json` |
| Sauvegarde complète | JSON (administrateur) | `/admin/sauvegarde.json` |
| Les observations de revue | PDF, Excel, JSON | `/revue/export/{fmt}` |

Le **dossier de contrôle** mérite une mention : c'est une archive ZIP qui contient un sommaire PDF, un
PDF et un JSON par élément, le fichier en vigueur de chaque document et un `manifeste.json` listant
les empreintes SHA-256 (preuve d'intégrité des fichiers). Code : `app/web/dossiers.py`.

Chaque export est **inscrit au journal** (qui, quoi, quand, quel format).

## 5.7 Comment ces données pourront être exploitées par les futurs agents IA

Les données ont été pensées pour être lisibles par un programme :

- **Format JSON documenté et stable** (`docs/structures-json.md`, `schemas/`), avec un numéro de
  version du format (`version_schema: "1.0"`).
- **Statut explicite de chaque champ** : un agent sait immédiatement ce qui manque (`manquant`), sans
  confondre avec « non applicable ».
- **Sources** : un agent pourra justifier chaque proposition en citant un document et une page.
- **Documents « source pour agents »** : case à cocher dans la GED, filtre dédié ; texte extrait
  disponible ; nature du document (référentiel « Natures de source »).
- **Origine** : la valeur `agent_ia` est **réservée** dans le schéma, pour distinguer plus tard ce qui
  vient d'un agent.

Ce point est développé en partie 8.

<!-- saut de page -->

# 6. Fonctionnement des modules

Chaque module est présenté selon la même grille. « Parcours utilisateur » décrit les clics ; « Logique
technique » explique ce qui se passe en dessous.

## 6.1 Connexion, installation et compte

- **Objectif métier** : réserver l'outil aux personnes autorisées.
- **Fonctionnalités** : création du premier administrateur, connexion, déconnexion, changement de mot
  de passe, expiration après inactivité.
- **Parcours** : premier lancement d'un environnement vide → page « Installation » (identifiant, nom,
  mot de passe de 12 caractères minimum) → page de connexion → tableau de bord.
- **Logique technique** : `app/web/auth.py`. La page d'installation n'est accessible que si **aucun
  compte n'existe**. À la connexion, la session est **vidée puis recréée** (protection contre la
  fixation de session). Les connexions et les refus sont journalisés. Expiration après
  `SESSION_MINUTES` (120 par défaut) d'inactivité.
- **Interactions** : tous les modules dépendent de `utilisateur_courant`.
- **Limites** : pas de limitation du nombre de tentatives de connexion ; pas de SSO ; pas de
  récupération de mot de passe autonome (c'est l'administrateur qui réinitialise).

## 6.2 Tableau de bord et recherche

- **Objectif métier** : donner une vue d'ensemble de l'activité, sans évaluer personne.
- **Fonctionnalités** : indicateurs (tâches non terminées, en retard, avancement, champs non
  renseignés des fiches et AIPD, documents à réviser), graphiques des tâches, demandes, violations et
  avis par statut, dix tâches en retard, recherche globale.
- **Parcours** : page d'accueil `/`. Chaque indicateur affiche sa **formule** et un lien vers la liste
  correspondante.
- **Logique technique** : `app/core/indicateurs.py`. Règle clé : **sans donnée, l'indicateur est
  « non calculable », jamais 0**. Le nombre de champs manquants est explicitement présenté comme une
  mesure de la **saisie**, pas de la conformité.
- **Interactions** : lit les tâches, les éléments, les documents ; respecte la confidentialité.
- **Limites** : indicateurs fixés dans le code ; pas de personnalisation par utilisateur.

## 6.3 Gestion de projet

- **Objectif métier** : organiser le travail de l'équipe RGPD (inspiration Monday.com).
- **Fonctionnalités** : projets (objectifs, participants, jalons), tâches (responsable, priorité,
  échéance, temps estimé et passé, checklist, dépendances, étiquettes, jalon), commentaires, liens vers
  n'importe quel élément. Cinq vues : **Tableau**, **Kanban** (glisser-déposer change le statut),
  **Calendrier**, **Gantt** (déplacer une barre change les dates), **Charge**.
- **Parcours** : Gestion de projet → choisir la vue → filtrer → ouvrir une tâche → modifier.
- **Logique technique** : `app/web/projets.py`, gabarits `taches/`, JavaScript `vues.js`. La vue
  Charge additionne, par personne et par semaine, le temps estimé des tâches non terminées affecté à la
  semaine de l'échéance ; elle se présente comme un **outil de répartition**, pas une évaluation. Les
  tâches sans estimation ou sans échéance sont comptées à part, jamais ignorées en silence.
- **Interactions** : une tâche peut être liée à un avis, une fiche, une analyse ; le rapport du DPO
  utilise l'avancement des projets et le « suivi des recommandations ».
- **Limites** : pas de notifications ni de rappels ; déplacement des barres du Gantt à la souris non
  testé dans un navigateur (la route serveur est testée).

## 6.4 Moteur commun des éléments (documentation, droits, violations, avis, contrats, sensibilisation)

Ces modules reposent tous sur le même moteur (`app/web/elements.py`, `app/core/enregistrements.py`).

- **Fonctionnalités communes** : liste filtrable, création, formulaire généré depuis le modèle de
  champs, sources par champ, « non applicable » justifié, tableau de lignes pour certains types,
  statut, responsable, confidentialité, commentaires, liens, historique des modifications, validation
  avec version figée, comparaison de versions, archivage (restauration par l'administrateur),
  exports, boutons d'agents grisés.
- **Parcours type** : Liste → « Nouveau » (intitulé seulement) → fiche avec compteur de champs
  renseignés / manquants / non applicables → « Modifier » → saisie, sources → « Enregistrer » →
  « Valider » quand la fiche est prête.

Particularités par module :

| Module | Particularités | Limites actuelles |
| --- | --- | --- |
| **Documentation RGPD** | fiches de traitement (registre exportable en PDF, Word, Excel, JSON), AIPD liée à sa fiche, politiques, mentions ; dossiers de contrôle (ZIP) | modèles de champs « brouillons tirés du RGPD » à valider par le DPO |
| **Exercice des droits** | registre des demandes, **confidentiel par défaut**, champ « référence du demandeur » plutôt que son identité | délai de réponse non calculé : l'échéance est saisie ; aucun accusé de réception envoyé |
| **Violations** | registre interne (art. 33.5), confidentiel par défaut | aucune évaluation du risque, aucune notification |
| **Avis RGPD** | sollicitation, instruction, avis rédigé par l'équipe, tâches liées | thématiques vides au départ |
| **Contrats** | fiche contrat ; analyses (tableau : point, extrait, constat, références, recommandation, clause) ; bibliothèque de clauses ; rédactions | bibliothèque et grille d'analyse **vides** : aucun référentiel contractuel fourni |
| **Sensibilisation** | campagnes (publics, période) et contenus (dont quiz sous forme de tableau) | thématiques vides ; pas de diffusion du quiz |

- **Interactions** : liens entre éléments (AIPD ↔ fiche, analyse → contrat parent), sources vers la
  GED, journal vers le rapport du DPO, indicateurs du tableau de bord.

## 6.5 Audits de conformité

- **Objectif métier** : recueillir les réponses des services à un questionnaire, sans les noter.
- **Fonctionnalités** : questionnaires (questions en tableau : rubrique, libellé, type de réponse,
  choix, obligatoire, aide), campagnes (questionnaire + services visés), saisie des réponses par
  service, rapport de campagne exportable.
- **Parcours** : créer un questionnaire → créer une campagne et choisir le questionnaire → « Nouvelle
  réponse » pour un service → saisir → consulter le rapport de campagne.
- **Logique technique** : `app/web/audits.py`. Chaque réponse est un élément de type `reponse_audit`
  qui mémorise la **version du questionnaire** utilisée. Une question sans réponse est affichée
  **« Non répondu »**, jamais « non conforme ».
- **Interactions** : référentiel « Services » ; journal ; catégorie « Audits » du rapport du DPO.
- **Limites** : aucune grille d'audit fournie ; les services ne saisissent pas eux-mêmes (pas de
  formulaire externe) ; aucune évaluation (bouton d'agent grisé).

## 6.6 Générateur de mentions d'information

- **Objectif métier** : obtenir rapidement une **trame** de mention conforme à la structure des
  articles 13 (collecte directe) ou 14 (collecte indirecte) du RGPD.
- **Fonctionnalités** : six questions (collecte, base légale, DPO désigné, transferts hors UE, décision
  automatisée, traitement automatisé) → trame assemblée avec références d'articles → enregistrement en
  tant que nouvelle mention (brouillon).
- **Parcours** : Générateur → répondre → la trame s'affiche avec les passages « [À compléter : …] »
  comptés → « Créer la mention ».
- **Logique technique** : `app/core/generateur.py` lit `app/seed/generateur_mentions.json`. Chaque
  bloc a une condition (`si`) et peut être réservé à un type de collecte (`seulement`). Exemple : le
  bloc « Retrait du consentement » n'apparaît que si la base légale est 6.1.a. **Aucune IA** : ce
  sont des règles « si… alors… ». La mention créée garde sa **provenance** : générateur, version des
  règles, réponses, personne (`origine: generateur_regles`).
- **Interactions** : crée un élément du type « Mention d'information ».
- **Limites** : modèles rédigés de la CNIL non repris ; consentement explicite de l'art. 9.2.a non
  distingué ; une seule base légale par trame (voir `docs/generateur-mentions.md`).

## 6.7 Rapport d'activité du DPO

- **Objectif métier** : produire le rapport d'activité sur une période à partir de ce qui est déjà
  tracé dans l'outil, complété à la main.
- **Fonctionnalités** : consolidation automatique des activités, activités saisies manuellement,
  éditeur de plan (sections, sous-sections, textes, blocs de données), choix des indicateurs, niveau
  « agrégé » ou « détaillé », validation qui **fige** le contenu, archivage du PDF dans la GED, exports,
  reprise du plan d'un rapport précédent.
- **Parcours** : Rapport d'activité → « Nouveau » (période) → éditeur (rédiger, retirer des activités,
  choisir les indicateurs) → aperçu → « Valider » (option : archiver le PDF dans la GED).
- **Logique technique** (`app/core/rapport.py`, règles détaillées dans `docs/rapport-activite.md`) :
  - une **activité** = un élément distinct ayant au moins un événement du journal dans la période.
    Dix modifications d'une même fiche = **une** activité (pas de double comptage) ;
  - une activité manuelle rattachée à un élément déjà compté le complète sans être recomptée ;
  - un élément confidentiel apparaît seulement par son type et son identifiant, jamais son intitulé ;
  - chaque indicateur affiche sa formule ; sans donnée : « non calculable ».

  Exemple fictif : sur le trimestre, `ft-0001` a été créée, modifiée trois fois et validée (5
  événements) → 1 activité « Registre des traitements ». Une réunion saisie à la main et rattachée à
  `ft-0001` → toujours 1 activité, avec la réunion en détail.
- **Interactions** : lit le journal de **tous** les modules, les tâches, les documents ; écrit dans la
  GED à la validation.
- **Limites** : graphiques à l'écran seulement (tableaux dans les exports) ; pas de charte graphique
  de l'établissement ; les indicateurs fondés sur des dates dépendent de leur saisie.

## 6.8 Documents (GED)

« GED » signifie gestion électronique des documents.

- **Objectif métier** : ranger les documents de référence et de preuve, avec leurs versions, et les
  rendre cherchables.
- **Fonctionnalités** : import contrôlé, métadonnées (catégorie, nature, services, année, auteur,
  source, URL, mots-clés, statut de validation, prochaine révision), versions successives, choix de la
  version en vigueur, téléchargement contrôlé, texte extrait consultable, **structure** d'un texte
  réglementaire (articles, alinéas saisis à la main), archivage, commentaires, case « source pour
  agents ».
- **Parcours** : Documents → « Nouveau » → métadonnées + fichier → fiche du document → « Nouvelle
  version » si besoin.
- **Logique technique** : `app/web/documents.py`, `app/core/ged.py`, `app/core/fichiers.py`. Le fichier
  est contrôlé (extension, signature, taille), stocké sous un nom aléatoire, son empreinte SHA-256
  calculée, son texte extrait et indexé. Un document **déclaré contenant des données personnelles est
  refusé** hors production.
- **Interactions** : sources des champs, dossiers de contrôle, archives des rapports, recherche globale.
- **Limites** : pas d'OCR ; pas d'antivirus ; la taille maximale est vérifiée après réception du fichier.

## 6.9 Référentiels

- **Objectif métier** : partager des listes communes et fiables (services, finalités, bases légales,
  catégories de données, statuts…).
- **Fonctionnalités** : consultation, ajout d'entrées, modification, **source** de chaque entrée
  (titre, URL, référence), état « à valider » / « validée », archivage, export JSON, création de
  référentiels.
- **Logique technique** : `app/web/referentiels.py`, données initiales `app/seed/donnees_initiales.py`.
  Le chargement initial est **idempotent** : il ne recrée que ce qui manque et **n'écrase jamais** une
  modification faite dans l'interface.
- **Contenu de départ** : les entrées issues du RGPD et du modèle de registre de la CNIL citent leur
  source et sont « à valider ». Les référentiels propres à l'établissement (services, finalités,
  sous-traitants, durées de conservation, thématiques) sont **vides**.
- **Limites** : les durées de conservation ne sont pas pré-remplies (aucune source vérifiée ligne par
  ligne).

## 6.10 Administration

- **Objectif métier** : gérer les comptes et le paramétrage.
- **Fonctionnalités** : création de comptes (mot de passe provisoire affiché **une seule fois**),
  changement de rôle, désactivation, réinitialisation de mot de passe, édition des modèles de champs
  (avec version et validation), journal filtrable, sauvegarde JSON.
- **Logique technique** : `app/web/admin.py`. Tout est réservé au rôle `admin`. Un administrateur ne
  peut pas se retirer lui-même ses droits.
- **Limites** : la sauvegarde JSON ne contient ni les fichiers, ni le journal, ni les versions, ni les
  liens, ni les commentaires, ni les observations de revue ; **il n'existe pas de fonction de
  restauration** depuis cette sauvegarde. Pour une copie complète, il faut copier le dossier
  `instance/<env>/` application arrêtée.

> **À savoir pour ton environnement de démonstration.** Le script `scripts/donnees_demo.py` crée le
> compte « demo » avec le rôle **membre**, pas administrateur. Comme la page « Installation » ne
> s'affiche que s'il n'existe aucun compte, ton environnement `demo` actuel **n'a pas
> d'administrateur** : le menu Administration t'est refusé. Pour en avoir un : exporte tes
> observations, arrête l'application, supprime le dossier `instance\demo`, relance l'application
> (`APP_ENV=demo`) et crée l'administrateur sur la page Installation, **puis** charge les données
> fictives avec `python -m scripts.donnees_demo` (application arrêtée).

## 6.11 API JSON

- **Objectif** : permettre à un autre programme (futurs agents compris) de **lire** les données.
- **Adresses** : `/api/types`, `/api/modeles/{cible}`, `/api/elements/{type}`,
  `/api/elements/{type}/{id}`, `/api/documents/{id}`, `/api/referentiels/{code}`.
- **Logique** : `app/web/api.py`. **Lecture seule**, mêmes règles d'accès que l'interface (session
  connectée, confidentialité).
- **Limites** : il faut être connecté par le navigateur (pas de jeton d'accès pour un programme) ;
  aucune écriture possible.

## 6.12 Mode revue du prototype (temporaire)

- **Objectif** : recueillir les observations du tuteur pendant l'atelier de validation.
- **Fonctionnalités** : bouton flottant « ✍ Observation » sur chaque page ; « Pointer un élément » ;
  type, priorité, texte ; page « Revue du prototype » avec filtres, traitement (statut, réponse) et
  exports.
- **Logique** : `app/revue/` (table `observations_revue`, sans lien avec les autres tables),
  `app/templates/revue/`, `app/static/js/revue.js`. Activé par défaut hors production, désactivable avec
  `MODE_REVUE=0`, **jamais actif en production**.
- **Limites** : observations visibles seulement dans l'environnement et sur le poste où elles ont été
  saisies.

<!-- saut de page -->

# 7. Sécurité et protection des données

> **Principe directeur.** Le prototype **n'est pas prêt à accueillir des données personnelles
> réelles**. Les mesures ci-dessous réduisent les risques sur un poste local avec des données
> fictives ; d'autres mesures doivent être définies, mises en œuvre et **vérifiées** avec la DSI avant
> toute donnée réelle.

## 7.1 Mesures effectivement implémentées **[OPÉRATIONNEL]**

Chaque ligne est présente dans le code et, sauf mention contraire, vérifiée par un test
(`tests/test_securite.py` et autres).

| Mesure | Risque réduit | Où dans le code |
| --- | --- | --- |
| Écoute sur `127.0.0.1` uniquement | accès depuis un autre ordinateur du réseau | `app/config.py` (`APP_HOST`) |
| Aucun appel sortant ; CSP `default-src 'self'` ; bibliothèques locales | fuite de données vers un service externe ; chargement de code tiers | `app/main.py`, `app/static/vendor/` |
| Mots de passe hachés Argon2, 12 caractères minimum | vol des mots de passe en cas de copie de la base | `app/core/securite.py`, `app/web/auth.py` |
| Session signée, `SameSite=Strict`, expiration après inactivité, session renouvelée à la connexion | usurpation de session, oubli de déconnexion | `app/main.py`, `utilisateur_courant` |
| Jeton anti-CSRF sur toute action POST | qu'un site piégé déclenche une action à ton insu | `verifier_csrf` |
| Quatre rôles contrôlés **côté serveur** à chaque action | qu'un lecteur modifie des données | `exiger_ecriture`, `exiger_admin`, `peut_modifier_tache` |
| Niveau « confidentiel » filtré **dans les requêtes SQL** (listes, recherche, API, exports, dossiers, rapport) | consultation indue d'une demande ou d'une violation | `filtre_visibilite`, `peut_voir` |
| Validation des entrées côté serveur ; échappement automatique des gabarits | données incohérentes ; injection de code dans les pages | `enregistrements.py`, Jinja2 |
| Requêtes via SQLAlchemy (paramètres liés) | injection SQL | partout |
| Contrôle des fichiers : liste blanche, signature réelle, taille, nom aléatoire, SHA-256 | dépôt d'un exécutable déguisé ; écrasement de fichiers | `app/core/fichiers.py` |
| Téléchargement uniquement par une route qui vérifie les droits ; noms de fichiers contrôlés | accès direct aux fichiers ; « traversée de répertoire » | `chemin_stocke`, `documents.py` |
| Refus d'un document déclaré « contient des données personnelles » hors production | import accidentel de données réelles | `documents.py` |
| Un dossier par environnement ; bandeau « données fictives » ; marquage `donnees_fictives` ; jeu de démo refusé en production | mélange données de test / données réelles | `app/config.py`, `scripts/donnees_demo.py` |
| Aucun secret dans le code ; clé générée au premier lancement, hors dépôt | fuite d'un secret via GitHub | `app/config.py`, `.gitignore` |
| Journal : connexions et refus, créations, modifications (différences), validations, exports, téléchargements | absence de traçabilité | `journaliser` |
| Pas de suppression définitive (archivage) ; versions figées ; révision contre les écrasements | perte de données | `enregistrements.py` |
| En-têtes : `X-Frame-Options: DENY`, `nosniff`, `no-referrer`, `no-store` | intégration de l'outil dans une page piégée ; mise en cache | `app/main.py` |
| Swagger désactivé | chargement de ressources externes | `app/main.py` |
| Minimisation : « référence du demandeur » plutôt que son identité ; rapport du DPO agrégé par défaut | collecte excessive | modèles de champs, `rapport.py` |

## 7.2 Limites connues de ces mesures

Il est important de connaître les limites, pour ne pas surestimer la protection :

- la CSP autorise les scripts et styles **intégrés dans la page** (`'unsafe-inline'`) : elle bloque les
  ressources externes, mais protège moins contre une injection de script ;
- le cookie de session n'exige pas HTTPS (`https_only=False`), car il n'y a pas de HTTPS en local ;
- la taille d'un fichier est vérifiée **après** sa réception complète ;
- aucun antivirus n'analyse les fichiers importés ;
- la base et les fichiers ne sont **pas chiffrés** sur le disque ;
- aucune limitation du nombre de tentatives de connexion ;
- le compte « demo » n'est pas administrateur et les rôles sont une **proposition à valider** ;
- aucun test d'intrusion ni audit de sécurité n'a été réalisé.

## 7.3 Mesures restant à mettre en œuvre **[ENVISAGÉ]**

Ces mesures sont listées dans `docs/securite.md`. **Aucune n'est développée.**

- Authentification de l'établissement (SSO) et politique de mots de passe ; limitation des tentatives.
- HTTPS (cookie `Secure`), hébergement interne, durcissement du serveur.
- Chiffrement des sauvegardes et, selon l'analyse de risque, de la base et des fichiers.
- PostgreSQL, migrations (Alembic), sauvegardes automatiques testées, plan de restauration.
- Antivirus sur les fichiers importés ; limite de taille appliquée avant réception complète.
- Matrice détaillée des droits par module ; durées de conservation du journal et des données.
- Tests de sécurité (audit, test d'intrusion) et revue du code.
- AIPD de l'outil lui-même et inscription au registre des traitements.

## 7.4 Conditions nécessaires avant une utilisation avec des données réelles

Une checklist à présenter à la DSI. Toutes les cases doivent être cochées **et vérifiées** :

1. [ ] hébergement interne validé par la DSI, en HTTPS ;
2. [ ] authentification de l'établissement (SSO) ou politique de mots de passe validée ;
3. [ ] matrice des rôles et des droits validée par le DPO ;
4. [ ] base de production (PostgreSQL ou choix DSI) avec migrations, sauvegardes chiffrées et
   restauration testée ;
5. [ ] antivirus et limites de taille sur les dépôts de fichiers ;
6. [ ] durées de conservation définies (données et journal) ;
7. [ ] AIPD de l'outil réalisée, traitement inscrit au registre ;
8. [ ] tests de sécurité réalisés et corrections appliquées ;
9. [ ] mode revue désactivé (il l'est automatiquement avec `APP_ENV=prod`) ;
10. [ ] modèles de champs et référentiels validés par le DPO.

<!-- saut de page -->

# 8. Intégration future des agents IA

## 8.1 Le principe retenu

Les agents IA seront **internalisés** (hébergés par l'établissement), **ne décideront rien seuls** et
**proposeront** des valeurs soumises à **validation humaine**. Le prototype ne contient **aucune IA**,
**aucun appel** à un service d'IA, **aucune dépendance** à Claude, à Anthropic ou à une autre API
externe. Tu peux le vérifier : aucune bibliothèque d'IA dans `requirements.txt`, aucun appel réseau
sortant dans le code.

![Agents IA](images/05-agents.png)

## 8.2 Éléments déjà préparés **[OPÉRATIONNEL]**

| Élément | Utilité pour un agent | Où |
| --- | --- | --- |
| Champ structuré (valeur, statut, sources, origine) | savoir quoi compléter et justifier chaque proposition | `app/core/champs.py`, `schemas/champ.schema.json` |
| Valeur `agent_ia` réservée pour `origine` | distinguer une valeur proposée par un agent | `docs/structures-json.md` |
| Table `propositions_agents` (agent, cible, champ, valeur proposée, sources, statut `en_attente_validation`, décision, motif) | file d'attente des propositions à valider | `app/models.py` (classe `Proposition`) |
| API JSON en lecture | lire les éléments, modèles, documents, référentiels | `app/web/api.py` |
| Formats JSON documentés et schémas | contrat d'échange stable | `schemas/`, `docs/structures-json.md` |
| Documents « source pour agents », nature de source, texte extrait, structure des textes | corpus documentaire identifié | `app/web/documents.py`, `app/core/fichiers.py` |
| Boutons grisés « Prévu en phase 2 » dans chaque type | emplacement des futures fonctions, visible par les utilisateurs | `fonctions_agent` dans `app/core/types.py`, `partials/macros.html` |
| Versions, journal, révision | tracer et annuler l'effet d'une proposition acceptée | `enregistrements.py`, `services.py` |

## 8.3 Éléments manquants **[ENVISAGÉ]**

- le choix et l'hébergement du modèle d'IA (aucun n'est choisi) ;
- l'**écran de validation** des propositions (accepter, modifier, refuser avec motif) ;
- la **création** de propositions : rien n'écrit dans `propositions_agents` aujourd'hui ;
- une **authentification machine** pour l'API (jeton de service) : l'API actuelle exige une session
  de navigateur ;
- des routes d'**écriture** contrôlées pour les propositions ;
- un découpage et une indexation des documents adaptés à l'IA (l'index actuel est un index de mots) ;
- l'OCR des documents scannés ;
- la journalisation spécifique des actions d'agents et l'évaluation de leur qualité.

## 8.4 Décisions techniques restant à prendre

| Décision | Options possibles | Qui décide |
| --- | --- | --- |
| Modèle d'IA et hébergement | modèle libre hébergé en interne, offre souveraine… | DSI, DPO, direction |
| Mode d'intégration | agents dans le même programme, ou service séparé appelant l'API | DSI |
| Authentification des agents | jeton de service, compte technique, certificat | DSI |
| Recherche documentaire | index de mots actuel, ou recherche « sémantique » (vecteurs) | DSI |
| Données transmises aux agents | minimisation, exclusion des éléments confidentiels | DPO |
| Règles de validation | qui valide, quels champs, double validation | DPO, équipe RGPD |
| Évaluation des agents | jeux de tests, revue humaine | équipe RGPD |

<!-- saut de page -->

# 9. Installation, maintenance et évolution

Les commandes sont données pour **Windows (PowerShell)**, ton poste de travail. Les équivalents Linux /
macOS sont dans le `README.md`.

## 9.1 Installer et lancer l'application

**Prérequis** : Python 3.11 ou plus récent. Vérifier avec `py --version`.

**Installation (une seule fois)**, dans PowerShell :

```powershell
cd "C:\Users\osmanisarr\OneDrive - Efrei\Bureau\outil-conformite-rgpd"
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Ce que font ces commandes :

- `cd` : se placer dans le dossier du projet ;
- `py -m venv .venv` : créer un **environnement virtuel**, c'est-à-dire un dossier `.venv` qui contient
  une copie de Python réservée au projet et ses bibliothèques (aucun mélange avec le reste du poste) ;
- `Set-ExecutionPolicy ...` : autoriser, **pour cette fenêtre seulement**, l'exécution du script
  d'activation ;
- `Activate.ps1` : « entrer » dans l'environnement virtuel (le préfixe `(.venv)` apparaît) ;
- `pip install -r requirements.txt` : télécharger et installer les bibliothèques listées.

**Données fictives (facultatif, une fois)** :

```powershell
$env:APP_ENV="demo"
python -m scripts.donnees_demo
```

**Lancer** (à chaque fois) :

```powershell
cd "C:\Users\osmanisarr\OneDrive - Efrei\Bureau\outil-conformite-rgpd"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
$env:APP_ENV="demo"
python -m app
```

Puis ouvrir **http://127.0.0.1:8000** dans le navigateur. **La fenêtre PowerShell doit rester ouverte**
tant que tu utilises l'application.

**Raccourci** : un fichier `lancer.bat` placé à la racine du projet peut tout faire en un double-clic :

```bat
@echo off
cd /d "%~dp0"
set APP_ENV=demo
start "" http://127.0.0.1:8000
.venv\Scripts\python.exe -m app
```

**Paramètres** : copier `.env.example` en `.env` pour régler `APP_ENV`, `APP_PORT`, `MAX_UPLOAD_MB`,
`SESSION_MINUTES` ou `MODE_REVUE` sans les retaper.

## 9.2 Arrêter et redémarrer

- **Arrêter** : dans la fenêtre PowerShell, **Ctrl+C**. Fermer la fenêtre a le même effet.
- **Redémarrer** : relancer `python -m app` (ou `lancer.bat`).
- **Quand faut-il redémarrer ?** Après toute modification d'un fichier `.py`, de
  `generateur_mentions.json` ou du `.env`. Une modification d'un gabarit HTML ou du CSS est en général
  visible après un simple rechargement de la page.

## 9.3 Retrouver les données

| Je cherche… | Où |
| --- | --- |
| la base de données | `instance\demo\outil_rgpd.sqlite` (ou `instance\dev\` si APP_ENV n'est pas défini) |
| les fichiers importés | `instance\demo\fichiers\` (noms aléatoires ; le nom d'origine est en base) |
| les observations du tuteur | dans l'application : « Revue du prototype » (`/revue`), export Excel |
| l'historique des actions | Administration → Journal (administrateur) |
| une copie de sauvegarde | arrêter l'application, copier tout le dossier `instance\demo\` |

Pour **explorer la base** sans programmer, le logiciel gratuit **DB Browser for SQLite** ouvre le fichier
`.sqlite` (en lecture, application arrêtée, pour éviter toute modification accidentelle).

> **Piège fréquent.** Si tu lances l'application sans `$env:APP_ENV="demo"`, elle utilise
> l'environnement `dev`, qui est **vide** : tu verras la page d'installation et tu croiras avoir perdu
> tes données. Elles sont intactes dans `instance\demo\`.

## 9.4 Modifier une fonctionnalité : la méthode

1. **Repérer** : trouver l'adresse de la page (barre du navigateur), puis la route correspondante dans
   `app/web/` (tableau 4.2) ; de là, suivre les fonctions appelées dans `app/core/`.
2. **Modifier** un seul point à la fois.
3. **Redémarrer** et vérifier à l'écran.
4. **Lancer les tests** : `pip install -r requirements-dev.txt` (une fois), puis `python -m pytest`.
5. **Ajouter un test** si la règle est importante (s'inspirer d'un test existant dans `tests/`).
6. **Documenter** dans `docs/` si une règle métier change.
7. **Enregistrer dans Git** (`git add`, `git commit`, `git push`) avec un message clair.

**Exemple** : ajouter « Délégué adjoint » comme nouveau champ de la fiche de traitement :
Administration → Modèles de champs → « Fiche de traitement » → ajouter une ligne (libellé, type
« Texte court ») → Enregistrer. Le modèle passe en version suivante, « à valider ». Les fiches
existantes affichent le nouveau champ en « Non renseigné ». Aucun code, aucun redémarrage.

## 9.5 Ajouter un module

**Cas 1 : un nouveau type d'élément** (par exemple un « Registre des sous-traitants » fictif).
Le moteur générique fait presque tout :

1. Dans `app/core/types.py`, ajouter un `TypeEnregistrement` (code, préfixe, libellés, rubrique,
   référentiel de statuts, formats d'export).
2. Dans `app/seed/donnees_initiales.py`, ajouter son modèle de champs dans `MODELES` (chargé
   automatiquement au prochain démarrage s'il n'existe pas encore). Si la rubrique est nouvelle,
   l'ajouter à `RUBRIQUES` (dans `types.py`) et au menu `NAVIGATION` (`app/web/commun.py`).
3. Pour qu'il apparaisse dans le rapport du DPO, l'ajouter à une catégorie de `CATEGORIES`
   (`app/core/rapport.py`).
4. Redémarrer ; la liste, les fiches, les versions, les exports, la recherche et l'API fonctionnent.
5. Les tests `test_elements.py` parcourent automatiquement tous les types : lancer `python -m pytest`.

**Cas 2 : un module avec des pages spécifiques** (comme les audits ou le rapport) :

1. créer `app/web/mon_module.py` avec un `router = APIRouter()` et ses routes, en réutilisant
   `utilisateur_courant`, `exiger_ecriture`, `filtre_visibilite`, `journaliser`, `rendu` ;
2. créer les gabarits dans `app/templates/mon_module/` (hériter de `base.html`) ;
3. déclarer le module dans la liste de `app/main.py` et dans `NAVIGATION` ;
4. s'il faut une table, l'ajouter dans `app/models.py` (elle sera créée au démarrage ; **en production,
   il faudra une migration Alembic**) ;
5. écrire des tests dans `tests/`.

## 9.6 Diagnostiquer les erreurs courantes

| Symptôme | Cause probable | Solution |
| --- | --- | --- |
| `python` ouvre le Microsoft Store | alias Windows | utiliser `py`, ou désactiver l'alias (Paramètres → Applications → Alias d'exécution) |
| « l'exécution de scripts est désactivée » | politique PowerShell | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `No such file` / `requirements.txt introuvable` | mauvais dossier | `cd` vers le dossier du projet |
| `ModuleNotFoundError: No module named 'fastapi'` | environnement virtuel non activé | `.venv\Scripts\Activate.ps1` |
| `set APP_ENV=demo` sans effet | `set` est une commande de l'invite CMD, pas de PowerShell | `$env:APP_ENV="demo"` |
| page « Installation » au lieu de mes données | mauvais environnement | vérifier `APP_ENV` |
| « address already in use » / port 8000 occupé | l'application tourne déjà dans une autre fenêtre | fermer l'autre fenêtre, ou `APP_PORT=8001` dans `.env` |
| « Jeton de sécurité invalide. Rechargez la page. » | page ouverte avant un redémarrage ou une reconnexion | recharger la page (F5) |
| « modifié par quelqu'un d'autre » (409) | modification concurrente, ou formulaire ancien | recharger, ressaisir |
| « Le contenu du fichier ne correspond pas à son extension » | fichier renommé ou corrompu | vérifier le fichier |
| « Format non accepté » | extension hors liste blanche | convertir (PDF, DOCX, XLSX, ODT, TXT, MD, EML, PNG, JPG) |
| 403 « Votre rôle ne permet pas… » | rôle lecteur, contributeur ou membre | se connecter avec le bon compte |
| « Réservé aux administrateurs » avec le compte demo | « demo » est membre | voir l'encadré de la partie 6.10 |
| `database is locked` | base ouverte dans un autre logiciel, ou synchronisation OneDrive | fermer DB Browser, mettre OneDrive en pause |
| la page s'affiche sans mise en forme | cache du navigateur | Ctrl+F5 |
| un graphique ou le Gantt ne s'affiche pas | erreur JavaScript | F12 → onglet Console, lire le message |

**Où lire les erreurs** : la fenêtre PowerShell affiche chaque requête et, en cas d'erreur serveur, la
**trace** (*traceback*) : la dernière ligne indique l'erreur, les lignes au-dessus indiquent le fichier
et le numéro de ligne concernés.

## 9.7 Maintenir le projet indépendamment de Claude Code

Le projet n'a **aucun lien technique** avec Claude ou Anthropic : c'est un projet Python standard,
maintenable par n'importe quel développeur Python. Pour en rester maîtresse :

- **Git et GitHub** : chaque modification est un *commit* daté, avec un message. `git log` montre
  l'historique ; on peut revenir en arrière. Garder le dépôt privé.
- **Les tests** sont ton filet de sécurité : les lancer avant chaque `git push`.
- **La documentation** (`docs/`) doit être tenue à jour avec le code ; ce guide aussi.
- **Les dépendances** : versions figées dans `requirements.txt`. Pour mettre à jour : changer une
  version, réinstaller, relancer les tests. Surveiller les avis de sécurité (par exemple avec
  `pip-audit`).
- **Les bibliothèques JavaScript** : remplacer le fichier dans `app/static/vendor/`, garder la licence,
  vérifier les pages concernées.
- **Compétences utiles à acquérir progressivement**, dans cet ordre : bases de Python (variables,
  fonctions, dictionnaires) → HTML et Jinja2 → SQL et SQLAlchemy → FastAPI → pytest. La documentation
  officielle de FastAPI (« Tutorial – User Guide ») est un excellent point de départ.
- **Passation** : avec ce guide, le README et `docs/architecture.md`, un développeur de la DSI doit
  pouvoir reprendre le projet.

<!-- saut de page -->

# 10. Préparation à la présentation du projet

## 10.1 Synthèse présentable en cinq minutes

**Minute 1 – Le besoin.** L'équipe RGPD gère des informations dispersées : registre, demandes de droits,
violations, contrats, avis, audits, sensibilisation. Il fallait un outil unique, traçable, qui ne
remplace pas l'expertise humaine.

**Minute 2 – La réponse.** Un prototype d'application web interne, autonome, sans IA, qui centralise
ces informations dans 15 types d'éléments et une dizaine de modules : gestion de projet avec Kanban et
Gantt, registres, GED, audits, générateur de mentions, rapport d'activité du DPO. Tout s'exporte en
PDF, Word, Excel et JSON.

**Minute 3 – Les principes qui font la différence.**
(1) L'outil n'invente rien : chaque champ est « renseigné », « manquant » ou « non applicable » avec
justification. (2) Une absence n'est jamais une non-conformité. (3) Chaque information garde sa
source. (4) Tout est journalisé et versionné. (5) Aucun indicateur ne mesure la performance
individuelle.

**Minute 4 – La technique et la sécurité.** Python, FastAPI, SQLite, sur un poste local, sans aucun
service externe. Mesures déjà en place : mots de passe hachés, rôles, confidentialité filtrée en base,
protection CSRF, contrôle des fichiers, séparation des environnements, données fictives uniquement.
188 tests automatisés réussis. Le prototype n'est **pas** prêt pour des données réelles : une liste
précise de mesures est à mettre en œuvre avec la DSI.

**Minute 5 – La suite.** Atelier de validation avec le tuteur (mode revue intégré), ajustements métier,
préparation à la production avec la DSI (SSO, HTTPS, PostgreSQL, sauvegardes), puis agents IA
internes, qui proposeront et ne décideront pas. L'architecture est déjà prête : champs sourcés, table
des propositions, API JSON.

## 10.2 Glossaire des termes techniques

| Terme | Définition simple |
| --- | --- |
| Agent IA | programme utilisant un modèle d'IA pour accomplir une tâche (ici : proposer des valeurs) |
| Alembic | outil qui applique les changements de structure d'une base de données (migrations) |
| API | porte d'entrée permettant à un programme de dialoguer avec un autre |
| Argon2 | algorithme recommandé pour transformer un mot de passe en empreinte irréversible |
| Archivage | retrait d'un élément des listes actives sans le supprimer |
| Backend | partie du logiciel qui s'exécute sur le serveur : règles, données |
| BM25 | méthode de classement des résultats de recherche par pertinence |
| CDN | serveur externe qui distribue des bibliothèques ; interdit ici |
| Champ (objet) | structure {valeur, statut, justification, sources, origine} d'une information |
| Commit | enregistrement daté d'un ensemble de modifications dans Git |
| Cookie | petit fichier conservé par le navigateur et renvoyé au serveur |
| CSP | *Content Security Policy* : règle indiquant au navigateur d'où il peut charger des ressources |
| CSRF | attaque où un site piégé fait exécuter une action à ton insu ; contrée par un jeton |
| CSS | langage de mise en forme des pages |
| Dépendance | bibliothèque externe dont le projet a besoin |
| Échappement | transformation des caractères spéciaux pour qu'ils s'affichent sans s'exécuter |
| Empreinte (hash) | résumé unique et irréversible d'un contenu (SHA-256, Argon2) |
| Environnement (APP_ENV) | dev, demo, test ou prod : chacun a ses propres données |
| Environnement virtuel | dossier `.venv` contenant Python et les bibliothèques du projet |
| Endpoint / route | adresse associée à une fonction du serveur |
| FastAPI | framework web Python utilisé pour le backend |
| Framework | boîte à outils qui impose une structure et fournit des fonctions prêtes |
| Frontend | partie du logiciel affichée dans le navigateur |
| FTS5 | module de recherche plein texte de SQLite |
| GED | gestion électronique des documents |
| Gabarit (template) | page HTML à trous complétée par le serveur |
| Git / GitHub | outil de suivi des versions du code / site qui héberge les dépôts Git |
| GET / POST | requête de lecture / requête d'action |
| HTML | langage de structure des pages web |
| HTTP / HTTPS | protocole d'échange web / sa version chiffrée |
| Idempotent | qui peut être exécuté plusieurs fois avec le même résultat |
| Index | structure qui accélère la recherche |
| JavaScript | langage exécuté dans le navigateur |
| Jinja2 | moteur de gabarits utilisé |
| JSON | format texte d'échange de données |
| JSON Schema | description formelle de la forme attendue d'un JSON |
| Journal | table `evenements` qui trace les actions |
| Middleware | traitement appliqué à toutes les requêtes (ex. en-têtes de sécurité) |
| Migration | modification contrôlée de la structure d'une base existante |
| OCR | reconnaissance de texte dans une image |
| ORM | outil qui fait correspondre tables et objets Python (SQLAlchemy) |
| Port | numéro qui identifie un service sur un ordinateur (ici 8000) |
| PostgreSQL | base de données serveur, conseillée pour la production |
| Référentiel | liste de valeurs partagée (services, bases légales…) |
| Requête | demande envoyée par le navigateur au serveur |
| Révision | compteur qui empêche d'écraser une modification simultanée |
| Rôle | ensemble de droits (admin, membre, contributeur, lecteur) |
| Session | mémoire de la connexion entre deux requêtes ; aussi, côté SQLAlchemy, la conversation avec la base |
| SHA-256 | algorithme d'empreinte utilisé pour vérifier l'intégrité des fichiers |
| SQL | langage d'interrogation des bases de données |
| SQLite | base de données contenue dans un seul fichier |
| SSO | authentification unique avec le compte de l'établissement |
| Test automatisé | scénario de vérification exécuté par un programme |
| uvicorn | serveur web qui exécute l'application |
| Version (d'un élément) | instantané figé lors d'une validation |
| WAL | mode de SQLite qui rend les écritures plus sûres |
| 127.0.0.1 | adresse désignant l'ordinateur lui-même |

## 10.3 Questions probables et réponses argumentées

### Questions du tuteur

**1. Pourquoi ne pas avoir utilisé un outil existant (logiciel RGPD du marché, SharePoint, Monday) ?**
Les outils du marché imposent leur modèle de données, sont souvent hébergés à l'extérieur et ne
permettent pas de maîtriser l'intégration future d'agents internes. Le prototype sert aussi à **préciser
le besoin** : il pourra être comparé à une solution du marché lors de la préparation avec la DSI.

**2. Comment garantir que l'outil n'invente pas d'informations ?**
Trois verrous dans le code : les éléments sont créés avec tous leurs champs vides ; le statut d'un
champ découle de sa valeur (`normaliser`) ; aucune fonction ne remplit une valeur sans saisie humaine
ou règle explicite (générateur, marqué `generateur_regles`). C'est vérifié par `tests/test_champs.py`.

**3. Pourquoi « Non renseigné » plutôt que « Non conforme » ?**
Une information absente signifie seulement qu'elle n'a pas été saisie. Conclure à une non-conformité
serait une évaluation juridique que l'outil n'a pas à faire. C'est une exigence du cahier des charges.

**4. Les modèles de champs sont-ils juridiquement validés ?**
Non. Ce sont des **brouillons tirés du texte du RGPD** (avec la référence d'article pour chaque champ),
marqués « à valider par le DPO » et modifiables dans l'interface. Leur validation fait partie de
l'étape 4.

**5. Qu'avez-vous réellement testé ?**
188 tests automatisés (création, saisie, versions, exports de chaque type, droits, confidentialité,
fichiers, rapport, générateur, mode revue) et une vérification dans Chrome de plusieurs pages. Non
testés : autres navigateurs, ouverture dans Microsoft Office, charge, plusieurs utilisateurs réels,
test d'intrusion (`docs/rapport-tests.md`).

### Questions de la direction

**6. Quel est l'intérêt pour l'établissement ?**
Un registre et des preuves centralisés et exportables (utile en cas de contrôle de la CNIL : dossier
de contrôle ZIP avec empreintes), un suivi des demandes et violations, un rapport d'activité du DPO
produit à partir des données réelles de l'activité, et une base prête pour des agents IA internes.

**7. Peut-on l'utiliser dès maintenant ?**
Pour une démonstration et des ateliers, oui, avec des données fictives. Pour des données réelles, non :
il faut d'abord les mesures de sécurité listées en partie 7.3 et 7.4.

**8. L'outil permet-il de surveiller le travail des agents de l'équipe ?**
Non, et c'est volontaire : aucun indicateur ne mesure la qualité du travail ni la performance
individuelle. La vue « Charge » est un outil de répartition des tâches, pas d'évaluation.

**9. Quel coût ?**
Les bibliothèques sont libres et gratuites (licences MIT, BSD…). Les coûts futurs sont l'hébergement
interne, le temps de la DSI pour la mise en production et la maintenance, et l'infrastructure des
agents IA.

### Questions de la DSI

**10. Pourquoi SQLite ? Est-ce adapté à la production ?**
SQLite est adapté au prototype mono-poste (choix validé). Pour la production, PostgreSQL est conseillé.
Le code passe par SQLAlchemy : seuls la recherche FTS5 et quelques filtres sur des colonnes JSON sont
propres à SQLite et devront être adaptés. Il faudra aussi configurer Alembic.

**11. Y a-t-il des appels vers l'extérieur ?**
Aucun. Les bibliothèques JavaScript sont servies localement, la CSP `default-src 'self'` interdit au
navigateur de charger quoi que ce soit d'externe, la documentation Swagger (qui chargerait un CDN) est
désactivée. Un test vérifie l'absence de CDN dans les pages.

**12. Où sont les secrets ?**
Aucun secret dans le code. La clé de session est générée au premier lancement dans
`instance/<env>/secret_key`, exclu de Git. Les mots de passe sont hachés en Argon2.

**13. Comment sont gérés les droits ?**
Quatre rôles (administrateur, membre, contributeur, lecteur), contrôlés côté serveur à chaque action,
plus un niveau « confidentiel » filtré dans les requêtes SQL. La matrice détaillée est à valider ; le
SSO de l'établissement est à étudier.

**14. Comment les fichiers sont-ils sécurisés ?**
Liste blanche d'extensions, vérification de la signature réelle, taille maximale, stockage sous un nom
aléatoire hors des fichiers publics, empreinte SHA-256, téléchargement uniquement via une route
contrôlée et journalisée. Manquent : antivirus et limite de taille avant réception.

**15. Comment déployer, sauvegarder, migrer ?**
Aujourd'hui : poste local, sauvegarde par copie du dossier `instance/` et export JSON (sans fonction de
restauration). Pour la production : hébergement interne derrière HTTPS, PostgreSQL, Alembic,
sauvegardes automatiques chiffrées et testées. Ces travaux sont l'objet de l'étape 5.

**16. Les agents IA vont-ils envoyer nos données à l'extérieur ?**
Le principe retenu est un hébergement **interne**. Aucun code d'IA n'existe aujourd'hui. Les agents
liront via l'API et écriront uniquement des **propositions** dans une table dédiée, validées par un
humain. Les choix de modèle et d'hébergement restent à faire avec la DSI et le DPO.

**17. Qui maintiendra le code ?**
C'est un projet Python standard, sans dépendance à un outil propriétaire ni à Claude. Il est documenté
(README, `docs/`, ce guide) et couvert par des tests. Un développeur Python de la DSI peut le reprendre.

**18. Comment vérifier que le code fait ce qu'on dit ?**
Lancer `python -m pytest`, lire `docs/rapport-tests.md`, et suivre les références de fichiers de ce
guide. Un audit de code indépendant est prévu avant la production.

## 10.4 Questionnaire d'autoévaluation

Réponds sans regarder le guide, puis compare avec le **corrigé séparé**
(`docs/guide/corrige-autoevaluation.md`). Compte un point par bonne réponse. Au-dessus de 24/30, tu
maîtrises le projet ; entre 15 et 24, relis les parties correspondantes ; en dessous de 15, reprends
le guide depuis la partie 2.

**Partie A – Questions à choix unique**

1. Que désigne l'adresse `127.0.0.1` ?
   *Choix :* a) un serveur de l'EFREI ; b) l'ordinateur lui-même ; c) le site GitHub ; d) la base de données.
2. Quel est le rôle de FastAPI ?
   *Choix :* a) stocker les données ; b) dessiner les graphiques ; c) associer les adresses à des fonctions
   Python et gérer les requêtes ; d) produire les PDF.
3. Où sont stockées les données de l'environnement `demo` ?
   *Choix :* a) sur GitHub ; b) dans `instance/demo/` ; c) dans `app/seed/` ; d) dans le navigateur.
4. Quels sont les trois statuts possibles d'un Champ ?
   *Choix :* a) vrai, faux, inconnu ; b) renseigne, manquant, non_applicable ; c) conforme, non conforme, à
   vérifier ; d) brouillon, validé, archivé.
5. Que se passe-t-il quand on coche « non applicable » sans justification ?
   *Choix :* a) le champ est enregistré vide ; b) le champ passe en « manquant » ; c) l'enregistrement est refusé
   avec un message ; d) l'outil propose une justification.
6. À quoi sert le numéro de `revision` ?
   *Choix :* a) compter les versions validées ; b) empêcher d'écraser une modification faite entre-temps ; c) numéroter les pages ; d) identifier l'utilisateur.
7. Quelle bibliothèque produit les fichiers Word ?
   *Choix :* a) ReportLab ; b) openpyxl ; c) python-docx ; d) Chart.js.
8. Que fait le jeton CSRF ?
   *Choix :* a) chiffre les données ; b) empêche un site piégé de déclencher une action à ta place ; c) accélère
   les pages ; d) remplace le mot de passe.
9. Dans quel fichier est décrit le type « Demande d'exercice de droits » ?
   *Choix :* a) `app/models.py` ; b) `app/core/types.py` ; c) `app/main.py` ; d) `app/static/js/app.js`.
10. Que contient aujourd'hui la table `propositions_agents` ?
    *Choix :* a) les propositions de l'IA intégrée ; b) rien, elle est réservée à la phase future ; c) les
    observations du tuteur ; d) les mots de passe.

**Partie B – Vrai ou faux (justifie)**

11. Le prototype envoie des données à un service d'IA externe.
12. Un indicateur sans donnée affiche 0.
13. Supprimer un élément l'efface définitivement de la base.
14. Ajouter un champ à la fiche de traitement nécessite de modifier le code Python.
15. Le compte « demo » est administrateur.
16. Les éléments confidentiels sont filtrés directement dans les requêtes à la base de données.
17. Dix modifications d'une même fiche comptent pour dix activités dans le rapport du DPO.
18. Le prototype peut accueillir des données personnelles réelles si l'on fait attention.
19. htmx est indispensable au fonctionnement actuel de l'interface.
20. Le mode revue est actif en production.

**Partie C – Questions ouvertes**

21. Explique avec tes mots la différence entre frontend, backend et stockage, en citant un fichier ou
    dossier pour chacun.
22. Décris les étapes qui se produisent quand tu cliques sur « Enregistrer » dans une fiche de
    traitement.
23. Pourquoi le projet utilise-t-il une « représentation intermédiaire » pour les exports ?
24. Pourquoi SQLite convient-il au prototype mais pas forcément à la production ?
25. Cite quatre mesures de sécurité opérationnelles et le risque que chacune réduit.
26. Cite quatre mesures à mettre en œuvre avant des données réelles.
27. Comment l'architecture prépare-t-elle les agents IA ? Cite trois éléments déjà présents et deux
    manquants.
28. Tu lances l'application et tu tombes sur la page « Installation » alors que tu avais des données.
    Que s'est-il probablement passé et que fais-tu ?
29. Comment ajouterais-tu un nouveau type d'élément « Registre des sous-traitants » ?
30. Ton tuteur demande : « Comment savez-vous d'où vient cette information dans la fiche ? » Que
    réponds-tu ?
