"""Connexion à la base SQLite (mode WAL, clés étrangères) et session SQLAlchemy."""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import parametres


class Base(DeclarativeBase):
    pass


engine = create_engine(
    f"sqlite:///{parametres.base_donnees}",
    connect_args={"check_same_thread": False, "timeout": 15},
)


@event.listens_for(engine, "connect")
def _pragmas(dbapi_connection, _record):  # pragma: no cover - configuration
    cur = dbapi_connection.cursor()
    cur.execute("PRAGMA journal_mode=WAL")
    cur.execute("PRAGMA foreign_keys=ON")
    cur.execute("PRAGMA synchronous=NORMAL")
    cur.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def creer_tables() -> None:
    from app import models  # noqa: F401  (enregistre les tables)

    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        # Index plein texte (recherche globale et documentaire)
        conn.execute(text(
            "CREATE VIRTUAL TABLE IF NOT EXISTS recherche USING fts5("
            "objet_type UNINDEXED, objet_id UNINDEXED, titre, contenu, "
            "tokenize = 'unicode61 remove_diacritics 2')"
        ))
