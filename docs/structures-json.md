# Structures JSON

Les schémas formels sont dans `schemas/` (JSON Schema 2020-12) et vérifiés par les tests.

## Champ (`schemas/champ.schema.json`)

```json
{
  "valeur": "Texte saisi",
  "statut": "renseigne",
  "justification": null,
  "origine": "saisie_humaine",
  "sources": [
    {"type": "document", "ref_id": "doc-0003", "localisation": "p. 4", "ajoute_le": "2026-12-21T10:00:00"},
    {"type": "saisie_directe", "ref_id": null, "extrait": "Entretien avec le service", "localisation": null, "ajoute_le": "…"}
  ]
}
```

- `statut` : `renseigne` (valeur non vide), `manquant` (aucune valeur), `non_applicable` (justification obligatoire, valeur nulle).
- `origine` : `saisie_humaine`, `generateur_regles` (générateur de mentions). `agent_ia` est réservé à la phase 2.

## Élément métier (`schemas/element.schema.json`)

Produit par `/api/elements/{type}/{id}` et par l'export JSON d'une fiche :

```json
{
  "meta": {"schema": "fiche_traitement", "version_schema": "1.0", "id": "ft-0001", "cree_le": "…", "cree_par": "usr-0001", "donnees_fictives": true},
  "modele": {"id": "mod-fiche_traitement", "version": 1},
  "intitule": "…", "version": 2, "etat_validation": "brouillon", "statut_id": "…", "confidentialite": "interne",
  "champs": {"finalites": {"valeur": "…", "statut": "renseigne", "sources": []}},
  "extra": {"lignes": []},
  "liens": [{"type": "aipd", "id": "aipd-0001"}]
}
```

## Registre

Export JSON d'un registre : `{"schema": "registre_<type>", "version_schema": "1.0", "elements": [<élément>, …]}`.

## Rapport d'activité (`schemas/rapport-activite.schema.json`)

Contenu calculé (brouillon) ou figé (validé) : période, niveau de détail, sections (texte, activités,
indicateurs), indicateurs avec leur formule, règles de calcul. Voir `docs/rapport-activite.md`.

## Dossier de contrôle

Archive ZIP : `00_sommaire.pdf`, un PDF et un JSON par élément, le fichier en vigueur de chaque document,
et `manifeste.json` (fichiers, versions, empreintes SHA-256).

## Référentiels et sauvegarde

- `/referentiels/export.json` : tous les référentiels avec leurs entrées, sources et états.
- `/admin/sauvegarde.json` (administrateur) : export complet des tables, sans les empreintes de mots de passe ni les fichiers.

## Règles du générateur de mentions

`app/seed/generateur_mentions.json` : questions, blocs (avec référence d'article et conditions),
formulations des bases légales et droits conditionnels. Voir `docs/generateur-mentions.md`.
