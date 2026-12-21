from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models import maintenant

TYPES_OBSERVATION = {"anomalie": "Anomalie", "suggestion": "Suggestion d'amélioration", "question": "Question",
                     "ergonomie": "Ergonomie", "metier": "Règle ou besoin métier", "autre": "Autre"}
PRIORITES = {"basse": "Basse", "normale": "Normale", "haute": "Haute"}
STATUTS = {"nouvelle": "Nouvelle", "en_cours": "En cours d'analyse", "traitee": "Traitée", "rejetee": "Non retenue"}


class ObservationRevue(Base):
    __tablename__ = "observations_revue"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    page: Mapped[str] = mapped_column(String(500))
    titre_page: Mapped[str | None] = mapped_column(String(300), nullable=True)
    module: Mapped[str | None] = mapped_column(String(60), nullable=True)
    element: Mapped[str | None] = mapped_column(String(300), nullable=True)  # zone ou fonctionnalité pointée
    type: Mapped[str] = mapped_column(String(20), default="autre")
    priorite: Mapped[str] = mapped_column(String(20), default="normale")
    texte: Mapped[str] = mapped_column(Text)
    statut: Mapped[str] = mapped_column(String(20), default="nouvelle")
    reponse: Mapped[str | None] = mapped_column(Text, nullable=True)
    auteur_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    traite_le: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
