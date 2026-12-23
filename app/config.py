"""Configuration de l'application, lue depuis l'environnement (et un éventuel fichier .env).

Aucun secret n'est écrit dans le code : la clé de session est générée au premier
lancement et stockée dans instance/<env>/secret_key (exclu du dépôt).
"""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _charger_env_fichier() -> None:
    fichier = RACINE / ".env"
    if not fichier.exists():
        return
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        os.environ.setdefault(cle.strip(), valeur.strip())


_charger_env_fichier()

ENVIRONNEMENTS = {"dev", "demo", "test", "prod"}


@dataclass(frozen=True)
class Parametres:
    env: str
    instance_dir: Path
    host: str
    port: int
    max_upload_octets: int
    session_minutes: int
    connexion_auto: bool = False  # mode démo local uniquement (voir charger_parametres)

    @property
    def base_donnees(self) -> Path:
        return self.instance_dir / "outil_rgpd.sqlite"

    @property
    def dossier_fichiers(self) -> Path:
        """Fichiers sources et versions de documents, séparés de la base."""
        return self.instance_dir / "fichiers"

    @property
    def donnees_fictives(self) -> bool:
        """Hors production, toute donnée est considérée comme fictive."""
        return self.env != "prod"

    def cle_secrete(self) -> str:
        chemin = self.instance_dir / "secret_key"
        if not chemin.exists():
            chemin.write_text(secrets.token_urlsafe(48), encoding="utf-8")
            try:
                chemin.chmod(0o600)
            except OSError:
                pass
        return chemin.read_text(encoding="utf-8").strip()


def charger_parametres() -> Parametres:
    env = os.environ.get("APP_ENV", "dev")
    if env not in ENVIRONNEMENTS:
        raise ValueError(f"APP_ENV inconnu : {env}")
    base = Path(os.environ.get("APP_INSTANCE_DIR", RACINE / "instance" / env))
    base.mkdir(parents=True, exist_ok=True)
    (base / "fichiers").mkdir(exist_ok=True)
    host = os.environ.get("APP_HOST", "127.0.0.1")
    # Connexion automatique au compte « demo » : seulement en environnement demo, sur le poste local.
    # Impossible en dev, test ou prod, et impossible si l'application écoute sur le réseau.
    connexion_auto = (os.environ.get("APP_CONNEXION_AUTO") == "1" and env == "demo"
                      and host in ("127.0.0.1", "localhost", "::1"))
    return Parametres(
        env=env,
        instance_dir=base,
        host=host,
        port=int(os.environ.get("APP_PORT", "8000")),
        max_upload_octets=int(os.environ.get("MAX_UPLOAD_MB", "20")) * 1024 * 1024,
        session_minutes=int(os.environ.get("SESSION_MINUTES", "120")),
        connexion_auto=connexion_auto,
    )


parametres = charger_parametres()
