"""Lancement local : python -m app (écoute sur 127.0.0.1 uniquement par défaut)."""
import uvicorn

from app.config import parametres

if __name__ == "__main__":
    uvicorn.run("app.main:app", host=parametres.host, port=parametres.port, reload=False)
