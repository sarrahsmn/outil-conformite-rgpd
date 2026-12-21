"""Chargement idempotent des référentiels et modèles initiaux (n'écrase jamais l'existant)."""
from __future__ import annotations

import re
import unicodedata

from sqlalchemy.orm import Session

from app.models import EntreeReferentiel, ModeleChamps, Referentiel
from app.seed.donnees_initiales import MODELES, REFERENTIELS


def slug(texte: str, longueur: int = 18) -> str:
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:longueur].strip("-") or "x"


def charger_donnees_initiales(db: Session) -> None:
    for code, libelle, groupe, description, attributs, entrees in REFERENTIELS:
        if db.get(Referentiel, code) is not None:
            continue
        db.add(Referentiel(code=code, libelle=libelle, groupe=groupe, description=description,
                           attributs=attributs, systeme=True))
        db.flush()
        for i, (lib, desc, attrs, source) in enumerate(entrees):
            eid = f"{_prefixe(code)}-{slug(lib)}"
            base, n = eid, 2
            while db.get(EntreeReferentiel, eid) is not None:
                eid, n = f"{base}-{n}", n + 1
            db.add(EntreeReferentiel(id=eid, referentiel=code, libelle=lib, description=desc,
                                     attributs=attrs or {}, source=source, etat="brouillon_a_valider",
                                     ordre=i))
            db.flush()
    for m in MODELES:
        if db.query(ModeleChamps).filter_by(cible=m["cible"]).first() is None:
            db.add(ModeleChamps(id=f"mod-{m['cible']}", cible=m["cible"], intitule=m["intitule"],
                                champs=m["champs"], note=m.get("note"), etat="brouillon_a_valider"))
    db.commit()


def _prefixe(code: str) -> str:
    return "".join(p[:3] for p in code.split("_"))[:9]
