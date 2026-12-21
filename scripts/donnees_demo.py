"""Charge un jeu de données FICTIVES pour une démonstration (atelier avec le tuteur).

Usage : APP_ENV=demo python -m scripts.donnees_demo
- refusé en production ;
- tous les libellés commencent par « [FICTIF] » : rien ne décrit l'EFREI ni une personne réelle ;
- crée un compte « demo » (membre) dont le mot de passe est affiché une seule fois.
"""
from __future__ import annotations

import secrets
import sys
from datetime import date, timedelta

from app.config import parametres
from app.core import enregistrements as en
from app.core import services as sv
from app.core.types import TYPES
from app.db import SessionLocal, creer_tables
from app.models import Projet, Tache, Utilisateur
from app.seed import charger_donnees_initiales
from app.web.auth import creer_utilisateur


def main() -> None:
    if parametres.env == "prod":
        sys.exit("Refusé : le jeu de démonstration ne peut pas être chargé en production.")
    creer_tables()
    with SessionLocal() as db:
        charger_donnees_initiales(db)
        if db.query(Utilisateur).filter_by(identifiant="demo").first():
            sys.exit("Données de démonstration déjà présentes.")
        mdp = secrets.token_urlsafe(12)
        u = creer_utilisateur(db, "demo", "Compte de démonstration", "membre", mdp)
        auj = date.today()
        for lib in ("[FICTIF] Service A", "[FICTIF] Service B"):
            from app.models import EntreeReferentiel
            db.add(EntreeReferentiel(id=f"ser-{sv.nouvel_id(db, 'demo')}", referentiel="services", libelle=lib, etat="brouillon_a_valider"))
        ft = en.creer(db, TYPES["fiche_traitement"], "[FICTIF] Gestion d'un fichier de contacts", u)
        en.creer(db, TYPES["aipd"], "[FICTIF] AIPD d'un outil de visioconférence", u)
        avis = en.creer(db, TYPES["avis"], "[FICTIF] Sollicitation sur un formulaire en ligne", u)
        ctr = en.creer(db, TYPES["contrat"], "[FICTIF] Contrat avec un prestataire d'hébergement", u)
        en.creer(db, TYPES["analyse_contrat"], "[FICTIF] Analyse du contrat d'hébergement", u, parent_id=ctr.id)
        en.creer(db, TYPES["demande"], "[FICTIF] Demande d'accès n° 1", u)
        en.creer(db, TYPES["campagne_sensibilisation"], "[FICTIF] Campagne de rentrée", u)
        p = Projet(id=sv.nouvel_id(db, "prj"), intitule="[FICTIF] Mise à jour du registre", responsable_id=u.id, cree_par=u.id,
                   date_debut=auj - timedelta(days=20), date_fin=auj + timedelta(days=60),
                   jalons=[{"date": str(auj + timedelta(days=30)), "libelle": "Revue intermédiaire"}])
        db.add(p)
        db.flush()
        statuts = sv.entrees(db, "statuts_tache")
        for i, (lib, debut, duree, st) in enumerate([("Recenser les traitements", -20, 10, 3), ("Compléter les fiches", -8, 20, 1),
                                                     ("Relire avec le DPO", 15, 7, 0), ("Valider le registre", 25, 5, 0)]):
            t = Tache(id=sv.nouvel_id(db, "tch"), intitule=f"[FICTIF] {lib}", projet_id=p.id, responsable_id=u.id, cree_par=u.id,
                      statut_id=statuts[st].id if statuts else None, date_debut=auj + timedelta(days=debut),
                      echeance=auj + timedelta(days=debut + duree), temps_estime_h=float(4 + 2 * i), ordre=i)
            db.add(t)
            db.flush()
            sv.journaliser(db, "creation", u.id, "tache", t.id)
            sv.indexer(db, "tache", t.id, t.intitule, "")
            if i == 1:
                sv.lier(db, "tache", t.id, "fiche_traitement", ft.id, u.id)
        tch = Tache(id=sv.nouvel_id(db, "tch"), intitule="[FICTIF] Rédiger le projet d'avis", responsable_id=u.id, cree_par=u.id,
                    statut_id=statuts[0].id if statuts else None, echeance=auj + timedelta(days=5))
        db.add(tch)
        db.flush()
        sv.lier(db, "tache", tch.id, "avis", avis.id, u.id)
        db.commit()
        print(f"Données fictives chargées dans {parametres.instance_dir}.")
        print(f"Compte de démonstration : identifiant « demo », mot de passe provisoire : {mdp}")


if __name__ == "__main__":
    main()
