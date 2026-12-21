---
title: "Corrigé du questionnaire d'autoévaluation"
subtitle: "Outil interne de conformité RGPD – à consulter après avoir répondu"
date: "21 décembre 2026"
lang: fr
---

# Corrigé du questionnaire d'autoévaluation

Ce corrigé accompagne la partie 10.4 du guide pédagogique (`docs/guide/guide-pedagogique.md`).
Pour chaque réponse, la partie du guide et le fichier du code à relire sont indiqués.

## Partie A – Questions à choix unique

| N° | Réponse | Explication | À relire |
| -- | --- | ------------------------------------------- | ------------- |
| 1 | b | `127.0.0.1` désigne l'ordinateur lui-même : l'application n'est pas accessible depuis le réseau. | 2.3 ; `app/config.py` |
| 2 | c | FastAPI reçoit les requêtes, applique les contrôles communs et appelle la fonction associée à l'adresse. | 3.2 ; `app/main.py` |
| 3 | b | Chaque environnement a son dossier `instance/<env>/`, exclu de Git. | 5.4 ; `app/config.py` |
| 4 | b | `renseigne`, `manquant`, `non_applicable`. « Conforme » n'existe pas : l'outil n'évalue pas. | 5.3 ; `app/core/champs.py` |
| 5 | c | `lire_champs` refuse avec le message « une justification est exigée pour non applicable ». | 5.2 ; `app/core/enregistrements.py` |
| 6 | b | Si la révision a changé depuis l'ouverture du formulaire, l'enregistrement est refusé (409). | 5.2 ; `verifier_revision` |
| 7 | c | python-docx (ReportLab fait les PDF, openpyxl les fichiers Excel, Chart.js les graphiques à l'écran). | 3.9 ; `app/core/exports.py` |
| 8 | b | Le jeton prouve que l'action vient bien d'une page de l'application. | 7.1 ; `verifier_csrf` |
| 9 | b | Le type est décrit dans `types.py` ; ses champs sont dans le modèle de champs. | 4.3 |
| 10 | b | La table existe mais rien n'y écrit : aucune IA n'est intégrée. | 8.2 ; `app/models.py` |

## Partie B – Vrai ou faux

| N° | Réponse | Justification | À relire |
| -- | --- | ------------------------------------------- | ------------- |
| 11 | Faux | Aucun appel sortant, aucune bibliothèque d'IA, CSP `default-src 'self'`. | 7.1, 8.1 |
| 12 | Faux | Il affiche « non calculable » : afficher 0 ferait croire à une mesure. | 6.2 ; `app/core/indicateurs.py` |
| 13 | Faux | Les éléments et documents sont archivés, jamais supprimés ; la restauration est réservée à l'administrateur. | 5.3 |
| 14 | Faux | Administration → Modèles de champs : sans code ni redémarrage. | 4.4, 9.4 |
| 15 | Faux | Il a le rôle « membre » ; l'environnement demo actuel n'a pas d'administrateur. | 6.10 |
| 16 | Vrai | `filtre_visibilite` ajoute la condition à la requête SQL : listes, recherche, API, exports. | 7.1 ; `app/core/securite.py` |
| 17 | Faux | Une activité = un élément distinct ayant au moins un événement dans la période : une seule activité. | 6.7 ; `app/core/rapport.py` |
| 18 | Faux | Ce n'est pas une question de prudence : les mesures de la partie 7.3 doivent être mises en œuvre et vérifiées. | 7.4 |
| 19 | Faux | htmx est chargée et configurée, mais aucune page ne l'utilise actuellement. | 3.11 |
| 20 | Faux | `revue_active()` renvoie faux dès que `APP_ENV=prod`. | 6.12 ; `app/web/commun.py` |

## Partie C – Questions ouvertes (éléments attendus)

**21. Frontend, backend, stockage.**
Le *frontend* est ce qui s'affiche dans le navigateur : pages HTML produites par les gabarits
(`app/templates/`), CSS (`app/static/css/app.css`), JavaScript (`app/static/js/`). Le *backend* est le
programme Python qui reçoit les requêtes, contrôle les droits et applique les règles (`app/main.py`,
`app/web/`, `app/core/`). Le *stockage* conserve les données : la base `instance/<env>/outil_rgpd.sqlite`
et les fichiers `instance/<env>/fichiers/`. Bonus : ils communiquent par HTTP sur `127.0.0.1:8000`, et le
backend parle à la base via SQLAlchemy.

**22. Clic sur « Enregistrer ».**
(1) Le navigateur envoie un POST avec les valeurs, le jeton CSRF et la révision. (2) Le jeton est
vérifié. (3) L'utilisateur est identifié par sa session, son rôle et son droit de voir l'élément sont
contrôlés. (4) Les valeurs sont lues et validées (dates, nombres, justification de « non applicable »),
puis normalisées (statut). (5) La révision est comparée. (6) Les différences sont calculées, inscrites
au journal ; l'index de recherche est mis à jour ; si l'élément était validé, une nouvelle version
brouillon s'ouvre. (7) Enregistrement en base, redirection vers la fiche. Voir 2.4.

**23. Représentation intermédiaire.**
On décrit une seule fois le contenu (titre, métadonnées, sections, tableaux, « Non renseigné »), puis
quatre fonctions le traduisent en PDF, Word, Excel et JSON. Avantages : contenu identique dans tous les
formats, moins de code, un nouveau format = une seule fonction. Voir 5.6 et `app/core/exports.py`.

**24. SQLite.**
Convient : un seul fichier, rien à installer, sauvegarde par copie, parfait pour un poste unique (choix
validé). Moins adapté à la production : accès simultanés nombreux via un réseau, gestion des droits et
des sauvegardes au niveau du serveur, haute disponibilité. PostgreSQL est conseillé ; le passage est
facilité par SQLAlchemy, sauf FTS5 et quelques filtres JSON à adapter. Voir 3.5.

**25. Quatre mesures opérationnelles (exemples, une par ligne suffit).**
Hachage Argon2 → vol des mots de passe ; jeton CSRF → action déclenchée par un site piégé ; filtrage
de la confidentialité dans les requêtes → consultation indue de demandes ou violations ; contrôle des
fichiers (liste blanche, signature, nom aléatoire) → exécutable déguisé ou écrasement de fichiers ;
écoute sur 127.0.0.1 → accès depuis le réseau ; CSP et bibliothèques locales → fuite vers l'extérieur ;
journal → absence de traçabilité ; révision → écrasement d'une saisie. Voir 7.1.

**26. Quatre mesures à mettre en œuvre.**
Parmi : SSO et limitation des tentatives ; HTTPS et hébergement interne ; chiffrement des sauvegardes
(voire de la base) ; PostgreSQL, Alembic, sauvegardes testées ; antivirus et limite de taille avant
réception ; matrice des droits ; durées de conservation ; tests d'intrusion ; AIPD de l'outil. Voir 7.3.

**27. Préparation des agents.**
Présents : Champ avec statut, sources et origine (`agent_ia` réservé) ; table `propositions_agents` ;
API JSON en lecture ; documents « source pour agents » et texte extrait ; boutons grisés ; schémas JSON
versionnés. Manquants : modèle d'IA et hébergement ; écran de validation ; écriture des propositions ;
authentification machine pour l'API ; recherche sémantique ; OCR. Voir 8.2 et 8.3.

**28. Page « Installation » inattendue.**
L'application a probablement été lancée dans un autre environnement (souvent `dev` par défaut, faute de
`$env:APP_ENV="demo"`), dont la base est vide. Les données sont intactes dans `instance\demo\`. Il faut
arrêter (Ctrl+C), définir `$env:APP_ENV="demo"` et relancer. **Ne pas** créer de compte dans le mauvais
environnement par réflexe. Voir 9.3.

**29. Nouveau type « Registre des sous-traitants ».**
Ajouter un `TypeEnregistrement` dans `app/core/types.py` (code, préfixe, libellés, rubrique, statuts,
exports, `registre` si l'on veut un registre exportable) ; ajouter son modèle de champs dans `MODELES`
(`app/seed/donnees_initiales.py`) ; si besoin, une rubrique et une entrée de menu ; l'ajouter à une
catégorie du rapport du DPO ; redémarrer ; lancer `python -m pytest` (les tests parcourent tous les
types). Voir 9.5.

**30. « D'où vient cette information ? »**
Chaque champ porte ses **sources** : soit un document de la GED avec une localisation (« doc-0003, p. 4 »),
soit une note de saisie directe (« Entretien avec le service »), avec la date d'ajout. Son **origine**
indique s'il a été saisi par un humain ou produit par le générateur de règles. L'historique de la fiche
montre qui a modifié le champ et quand, avec l'ancienne et la nouvelle valeur. Les sources apparaissent
aussi dans les exports. Voir 5.3 et `app/core/enregistrements.py` (`lire_champs`, `representation`).

## Barème

- 25 à 30 : tu maîtrises le projet et peux le défendre.
- 15 à 24 : bonne base ; relis les parties signalées pour tes erreurs.
- moins de 15 : reprends le guide à partir de la partie 2, puis refais le questionnaire.
