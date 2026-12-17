import os
from functools import lru_cache

from dotenv import load_dotenv
from sqlalchemy import create_engine

# Lee el archivo .env de la raíz del proyecto (dos carpetas arriba)
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))


@lru_cache
def get_engine():
    """Crea la conexión a Supabase solo cuando alguien la necesita."""
    return create_engine(os.environ["DATABASE_URL"])