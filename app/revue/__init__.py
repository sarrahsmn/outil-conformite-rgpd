"""Mode revue du prototype (temporaire).

Permet au tuteur et aux testeurs de déposer des observations contextualisées (page, module,
élément) pendant l'atelier de validation. Module indépendant :
- désactivé par MODE_REVUE=0, et jamais actif en production (APP_ENV=prod) ;
- retirable en supprimant ce dossier, le gabarit templates/revue/ et la ligne qui l'inclut dans app/main.py ;
- ses observations sont dans une table dédiée (observations_revue) qui n'est liée à aucune autre.
"""
