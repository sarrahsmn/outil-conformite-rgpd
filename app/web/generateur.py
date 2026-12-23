"""Générateur de mentions : questionnaire guidé → mention fondée sur les articles 13 et 14 du RGPD.

Les précisions peuvent être proposées à partir des paramètres de l'établissement et d'une fiche de
traitement ; elles restent visibles et modifiables, et la mention créée cite d'où vient chacune.
"""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core import champs as ch
from app.core import enregistrements as en
from app.core import etablissement as etab
from app.core import services as sv
from app.core.generateur import generer, precisions_applicables, regles
from app.core.securite import exiger_ecriture, filtre_visibilite, peut_ecrire_metier, peut_voir, utilisateur_courant
from app.core.types import TYPES
from app.db import get_db
from app.models import Enregistrement, EntreeReferentiel, Utilisateur, maintenant
from app.web.commun import rendu

router = APIRouter()

# Champs de la fiche de traitement repris pour chaque précision (clé « fiche » dans les règles)
CHAMPS_FICHE = {"finalites": ["finalites_detail", "finalites"], "donnees": ["donnees"], "destinataires": ["destinataires"],
                "transferts": ["transferts"], "durees": ["durees", "durees_detail"]}


def _fiche(db: Session, u: Utilisateur, fiche_id: str | None) -> Enregistrement | None:
    if not fiche_id:
        return None
    f = db.get(Enregistrement, fiche_id)
    if f is None or f.type != "fiche_traitement" or not peut_voir(u, f):
        return None
    return f


def valeurs_fiche(db: Session, fiche: Enregistrement) -> dict[str, tuple[str, list[str]]]:
    """Pour chaque nature de précision : (texte, libellés des champs utilisés). Champs vides ignorés."""
    defs = {d["cle"]: d for d in en.definitions(db, "fiche_traitement")}
    r = en.resolveur(db)
    res = {}
    for nature, cles in CHAMPS_FICHE.items():
        morceaux, libelles = [], []
        for cle in cles:
            c = ch.normaliser(fiche.champs.get(cle))
            if c["statut"] != "renseigne" or cle not in defs:
                continue
            morceaux.append(ch.valeur_affichee(c, defs[cle], r))
            libelles.append(defs[cle]["libelle"])
            if nature == "finalites":
                break  # la description rédigée suffit ; sinon la liste des finalités
        if morceaux:
            res[nature] = ("\n".join(morceaux), libelles)
    return res


def base_legale_fiche(db: Session, fiche: Enregistrement) -> str | None:
    """Lettre a–f si la fiche indique une seule base légale (attribut « article » du référentiel)."""
    v = ch.normaliser(fiche.champs.get("base_legale")).get("valeur") or []
    if len(v) != 1:
        return None
    e = db.get(EntreeReferentiel, v[0])
    m = re.search(r"6\.1\.([a-f])", ((e.attributs or {}).get("article") or "") if e else "")
    return m.group(1) if m else None


def propositions(db: Session, fiche: Enregistrement | None) -> dict[str, dict]:
    """Valeur proposée et origine de chaque précision, avant toute saisie."""
    params = etab.valeurs(db)
    vf = valeurs_fiche(db, fiche) if fiche else {}
    res = {}
    for p in regles().get("precisions", []):
        if p.get("parametre") and params.get(p["parametre"]):
            res[p["cle"]] = {"valeur": params[p["parametre"]], "origine": "parametre"}
        elif p.get("fiche") and p["fiche"] in vf:
            res[p["cle"]] = {"valeur": vf[p["fiche"]][0], "origine": "fiche", "champs": vf[p["fiche"]][1]}
    return res


def _lire(params, fiche_props: dict) -> tuple[dict, dict]:
    reponses = {q["cle"]: params.get(q["cle"], "") for q in regles()["questions"]}
    precisions = {}
    for p in regles().get("precisions", []):
        cle = f"p__{p['cle']}"
        precisions[p["cle"]] = params.get(cle) if cle in params else fiche_props.get(p["cle"], {}).get("valeur", "")
    return reponses, precisions


@router.get("/generateur")
def page(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    fiche = _fiche(db, u, request.query_params.get("fiche"))
    props = propositions(db, fiche)
    reponses, precisions = _lire(request.query_params, props)
    if fiche and not reponses.get("base_legale"):
        reponses["base_legale"] = base_legale_fiche(db, fiche) or ""
    resultat = generer(reponses, precisions) if any(reponses.values()) else None
    fiches = filtre_visibilite(db.query(Enregistrement).filter_by(type="fiche_traitement", archive=False),
                               Enregistrement, u).order_by(Enregistrement.intitule).all()
    return rendu(request, "generateur/page.html", {
        "rubrique": "generateur", "r": regles(), "reponses": reponses, "precisions": precisions, "props": props,
        "applicables": precisions_applicables(reponses) if resultat and resultat["complet"] else [],
        "resultat": resultat, "peut_ecrire": peut_ecrire_metier(u), "fiche": fiche, "fiches": fiches,
        "parametres_saisis": bool(etab.valeurs(db))})


@router.post("/generateur/creer-mention")
async def creer_mention(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    fiche = _fiche(db, u, form.get("fiche"))
    props = propositions(db, fiche)
    reponses, precisions = _lire(form, props)
    res = generer(reponses, precisions)
    if not res["complet"]:
        raise HTTPException(400, "Répondez à toutes les questions avant de créer la mention.")
    intitule = (form.get("intitule") or "").strip() or "Mention d'information (générée)"
    maintenant_iso = maintenant().isoformat()
    sources = [{"type": "saisie_directe", "ref_id": None, "localisation": f"RGPD art. {res['article']}",
                "extrait": f"Produite par le générateur de mentions (règles v{res['version_regles']}) à partir des réponses de "
                           f"{u.nom_affiche}." + (f" {res['a_completer']} passage(s) [À compléter] restent à rédiger."
                                                  if res["a_completer"] else ""), "ajoute_le": maintenant_iso}]
    # Provenance de chaque précision : reprise telle quelle d'un paramètre ou de la fiche, sinon saisie
    origines = {}
    params = etab.lire(db)
    applicables = {p["cle"]: p for p in precisions_applicables(reponses)}
    utilisees_fiche = []
    for cle, valeur in precisions.items():
        if cle not in applicables or not (valeur or "").strip():
            continue
        prop = props.get(cle)
        if prop and prop["valeur"].strip() == valeur.strip():
            origines[cle] = prop["origine"]
            if prop["origine"] == "fiche":
                utilisees_fiche.extend(prop["champs"])
        else:
            origines[cle] = "saisie"
    for cle in sorted({applicables[c]["parametre"] for c, o in origines.items() if o == "parametre"}):
        sources.append(etab.source(params[cle], sv.nom_utilisateur(db, params[cle].modifie_par)))
    if fiche and utilisees_fiche:
        sources.append({"type": "element", "ref_id": fiche.id, "localisation": None,
                        "extrait": "champs repris : " + ", ".join(dict.fromkeys(utilisees_fiche)), "ajoute_le": maintenant_iso})
    champs = {"texte": {"valeur": res["texte"], "statut": "renseigne", "sources": sources, "origine": "generateur_regles"}}
    if fiche:
        champs["traitements"] = {"valeur": [fiche.id], "statut": "renseigne", "sources": [], "origine": "saisie_humaine"}
    obj = en.creer(db, TYPES["mention"], intitule, u, champs_initiaux=champs)
    extra = dict(obj.extra or {})
    extra["generateur"] = {"reponses": reponses, "version_regles": res["version_regles"],
                           "precisions": {k: origines[k] for k in origines}, "fiche": fiche.id if fiche else None}
    obj.extra = extra
    if fiche:
        sv.lier(db, "mention", obj.id, "fiche_traitement", fiche.id, u.id)
    sv.journaliser(db, "generation", u.id, "mention", obj.id, detail="Mention créée par le générateur de mentions")
    db.commit()
    return RedirectResponse(f"/elements/mention/{obj.id}", status_code=303)
