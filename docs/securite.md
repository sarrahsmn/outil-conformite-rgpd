# Sécurité

Le prototype applique des mesures de base. Il **n'est pas prêt pour des données personnelles réelles** :
les mesures listées en fin de document doivent d'abord être définies, mises en œuvre et vérifiées
avec la DSI.

## Mesures en place

| Exigence | Mise en œuvre dans le prototype |
| --- | --- |
| Minimisation | champs « référence du demandeur » plutôt qu'identité ; refus d'import d'un document déclaré « contient des données personnelles » hors production ; vue agrégée par défaut dans le rapport du DPO |
| Confidentialité | niveau « confidentiel » sur les éléments, documents, tâches, projets, rapports ; visibles uniquement par l'administrateur, le créateur, le responsable et les personnes autorisées ; filtrage appliqué dans les requêtes, la recherche, les exports, les dossiers, l'API et le rapport (intitulés masqués) |
| Habilitations | rôles administrateur, membre, contributeur (ses tâches seulement), lecteur ; contrôlés côté serveur à chaque action |
| Validation des entrées | dates, nombres, listes et références contrôlées côté serveur ; URL limitées à http(s) ; échappement automatique des gabarits |
| Téléchargement des documents | liste blanche d'extensions, vérification de la signature réelle du fichier, taille maximale (MAX_UPLOAD_MB), stockage sous un nom aléatoire hors des fichiers statiques, empreinte SHA-256 |
| Accès aux fichiers | téléchargement uniquement via une route qui vérifie les droits ; noms de fichiers contrôlés (aucun chemin relatif) ; chaque téléchargement est journalisé |
| Séparation dev / réel | un dossier d'instance par environnement (base, fichiers, clé) ; bandeau « données fictives » hors production ; données marquées fictives ; jeu de démonstration refusé en production |
| Secrets | aucun secret dans le code ; clé de session générée au premier lancement dans le dossier d'instance (exclu du dépôt) ; mots de passe hachés (Argon2) ; mot de passe provisoire affiché une seule fois |
| Services externes | aucun appel sortant ; CSP `default-src 'self'` ; bibliothèques servies localement ; documentation Swagger désactivée (elle chargerait un CDN) |
| Traçabilité | journal des connexions (et refus), créations, modifications (différences), validations, archivages, exports, téléchargements |
| Pertes de données | pas de suppression définitive (archivage) ; versions figées ; sauvegarde JSON ; base SQLite en mode WAL |
| Accès simultanés | numéro de révision : une modification concurrente est refusée au lieu d'écraser l'autre |
| Archives | documents et éléments archivés restent soumis aux mêmes règles d'accès ; restauration réservée à l'administrateur |
| Recherche, téléchargements, exports | mêmes restrictions d'accès que la consultation |
| Formulaires | jeton anti-CSRF sur toutes les actions ; cookie de session `SameSite=Strict` ; expiration après inactivité (SESSION_MINUTES) |
| En-têtes | CSP, X-Frame-Options DENY, nosniff, no-referrer, no-store |
| Connexion automatique (démo) | `APP_CONNEXION_AUTO=1` ouvre directement le compte « demo », uniquement si `APP_ENV=demo`, si l'application écoute sur 127.0.0.1 et si la requête vient du poste lui-même ; sans effet en dev, test et production ; chaque ouverture est journalisée (`connexion_auto`). Utilisé par `lancer-demo.bat` |
| Aperçu en ligne | l'aperçu cliquable (artefact privé) est une copie statique des pages du jeu de démonstration fictif ; il ne contient aucune donnée réelle et n'enregistre que les observations de revue |

## À traiter avant toute donnée réelle (préparation à la production, avec la DSI)

- Authentification de l'établissement (SSO) et politique de mots de passe ; limitation des tentatives de connexion.
- HTTPS (cookie `Secure`), hébergement interne, durcissement du serveur.
- Chiffrement des sauvegardes et, selon l'analyse de risque, de la base et des fichiers.
- PostgreSQL, migrations (Alembic), sauvegardes automatiques testées, plan de restauration.
- Analyse antivirus des fichiers importés ; limite de taille appliquée avant la réception complète du fichier.
- Revue des droits (matrice détaillée par module), durées de conservation du journal et des données.
- Tests de sécurité (audit, test d'intrusion) et revue du code.
- AIPD de l'outil lui-même et inscription au registre.
