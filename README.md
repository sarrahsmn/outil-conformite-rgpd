# Outil interne de conformité RGPD – prototype

Prototype fonctionnel d'un outil de pilotage de la conformité RGPD pour l'équipe RGPD de l'établissement.
Il sert de support à l'atelier de validation avec le tuteur, puis aux ajustements métier, avant
toute préparation à la production avec la DSI.

> **Prototype – données fictives uniquement.** Le prototype n'est pas prêt à accueillir des données
> personnelles réelles : les mesures de sécurité nécessaires doivent d'abord être définies,
> mises en œuvre et vérifiées avec la DSI (voir [docs/securite.md](docs/securite.md)).

## Principes

- **Autonome** : aucune dépendance à un service d'intelligence artificielle ni à un service externe.
  Toutes les bibliothèques JavaScript sont servies localement (aucun CDN).
- **Aucune IA** à ce stade. Les fonctions prévues pour les futurs agents sont visibles mais grisées
  (« Prévu en phase 2 »).
- **Aucune information inventée** : un champ vide est « Non renseigné » ; « Non applicable » exige
  une justification ; chaque valeur peut porter ses sources ; une absence n'est jamais présentée
  comme une non-conformité.
- **Modèles et référentiels à valider** : les modèles de champs sont des brouillons tirés du texte
  du RGPD ; les référentiels de base citent leur source publique (RGPD, CNIL). Tout est
  « à valider par le DPO » et modifiable dans l'interface.

## Modules

Le menu regroupe les modules en 9 rubriques, par mission du DPO : À traiter (accueil), Registre et
documentation, Demandes et incidents, Conseil et contrats, Contrôle et sensibilisation, Pilotage,
Agents IA, Ressources, Paramètres. L'accueil « À traiter » liste ce qui demande une action (demandes
dont l'échéance saisie approche, violations en cours, mes tâches, politiques à revoir, éléments à
valider), chaque liste avec sa règle. Les fiches sont présentées en sections, avec une barre de
progression et une saisie champ par champ sur la fiche ; les demandes et les violations se créent
avec un assistant en étapes ; les liens se font en tapant quelques mots du titre.

| Module | Contenu |
| --- | --- |
| Tableau de bord | Indicateurs avec leur mode de calcul, graphiques, tâches en retard, activité récente |
| Gestion de projet | Projets, tâches, vues Tableau, Kanban, Calendrier, Gantt, Charge |
| Exercice des droits | Registre des demandes (confidentiel par défaut) |
| Violations de données | Registre interne des violations (art. 33.5) |
| Avis RGPD | Sollicitations et avis rédigés |
| Contrats | Contrats, analyses contractuelles, bibliothèque de clauses (vide au départ), rédactions |
| Sensibilisation | Campagnes, contenus, quiz |
| Audits | Questionnaires, campagnes, réponses par service, rapport de campagne (sans évaluation) |
| Documentation RGPD | Fiches de traitement (registre), AIPD, politiques, mentions, dossiers de contrôle |
| Politique de confidentialité | Politiques reliées au registre : signalement « à revoir » et tâche quand une fiche ou un contrat change, construction du texte depuis le registre |
| Générateur de mentions | Mention art. 13/14 à partir de questions et de précisions (reprises des paramètres de l'établissement ou d'une fiche, avec leur source) |
| Rapport d'activité du DPO | Consolidation des activités, éditeur, indicateurs, figeage, exports, archivage GED |
| Documents (GED) | Import contrôlé, versions, extraction de texte, recherche, structure des textes |
| Agents IA | Préparation des futurs agents : fonctions prévues, propositions à valider, journal, carnet de questions. Aucun agent ni IA intégrés |
| Listes de valeurs (référentiels) | Listes communes, sources, validation, archivage |
| Administration | Comptes locaux, paramètres de l'établissement, modèles de champs, journal, sauvegarde JSON |
| Revue du prototype | Mode temporaire pour les observations du tuteur (voir plus bas) |

Exports : PDF, Word, Excel (pour les contenus en tableau) et JSON, à partir d'une représentation
commune. Les champs manquants sont imprimés « Non renseigné ».

## Installation et lancement (poste local)

Prérequis : Python 3.11 ou plus récent (le prototype a été testé avec Python 3.13).

```bash
python -m venv .venv
. .venv/bin/activate            # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # facultatif : ajuster les paramètres
python -m app                   # http://127.0.0.1:8000
```

Au premier lancement, la page « Installation » crée le compte administrateur local (mot de passe
de 12 caractères minimum, enregistré sous forme d'empreinte Argon2). L'application écoute
uniquement sur `127.0.0.1`.

### Environnements

`APP_ENV` vaut `dev` (défaut), `demo`, `test` ou `prod`. Chaque environnement a son propre dossier
`instance/<env>/` (base SQLite, fichiers déposés, clé de session générée au premier lancement).
Le dossier `instance/` est exclu du dépôt. `APP_INSTANCE_DIR` permet de choisir un autre dossier.

### Lancement en double-clic (Windows, mode démo)

`lancer-demo.bat` crée l'environnement Python au premier lancement, charge le jeu de démonstration
s'il n'existe pas encore, ouvre le navigateur sur http://127.0.0.1:8000 et se connecte directement au
compte « demo », sans mot de passe. Cette connexion automatique n'existe qu'en mode démo, sur le poste
local (voir `docs/securite.md`). Fermer la fenêtre noire arrête l'outil.

### Jeu de données de démonstration

```bash
APP_ENV=demo python -m scripts.donnees_demo
APP_ENV=demo python -m app
```

Crée un compte « demo » (mot de passe provisoire affiché une fois) et quelques éléments
dont tous les libellés commencent par « [FICTIF] ». Refusé en production.

## Mode revue (atelier avec le tuteur)

Un bouton « ✍ Observation » apparaît sur chaque page. Il enregistre la page, le module, l'élément
pointé (bouton « Pointer un élément »), le type, la priorité et le texte de l'observation. La page
« Revue du prototype » centralise les observations, avec filtres, suivi (statut, réponse) et
export Excel, PDF ou JSON.

- Désactivation : `MODE_REVUE=0` dans `.env`. Le mode n'est **jamais** actif avec `APP_ENV=prod`.
- Suppression complète : retirer `app/revue/`, `app/templates/revue/`, `app/static/js/revue.js` et le
  bloc « Mode temporaire de revue » de `app/main.py`. Aucune autre partie n'en dépend.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Les tests utilisent une base et un dossier de fichiers temporaires, jamais l'instance de travail.
Voir [docs/rapport-tests.md](docs/rapport-tests.md) pour ce qui a été vérifié et ce qui ne l'a pas été.

## Documentation

- [docs/guide/guide-pedagogique.md](docs/guide/guide-pedagogique.md) (aussi en PDF et Word dans `docs/guide/`) : guide pédagogique complet du projet, avec questionnaire d'autoévaluation et [corrigé séparé](docs/guide/corrige-autoevaluation.md)
- [docs/architecture.md](docs/architecture.md) : structure du code, modèle de données, choix techniques
- [docs/structures-json.md](docs/structures-json.md) et [schemas/](schemas/) : formats d'échange
- [docs/rapport-activite.md](docs/rapport-activite.md) : règles de consolidation et indicateurs du rapport du DPO
- [docs/generateur-mentions.md](docs/generateur-mentions.md) : règles du générateur
- [docs/securite.md](docs/securite.md) : mesures en place et travaux avant production
- [docs/correspondance-besoins.md](docs/correspondance-besoins.md) : besoins exprimés et réalisation
- [docs/limites.md](docs/limites.md) : limites connues du prototype
- [docs/rapport-tests.md](docs/rapport-tests.md) : tests exécutés

## Bibliothèques tierces servies localement

htmx 2.0 (0BSD), SortableJS 1.15 (MIT), Chart.js 4.6 (MIT), Frappe Gantt 1.4.2 (MIT),
FullCalendar 6.1 (MIT). Licences dans `app/static/vendor/`.
