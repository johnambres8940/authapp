"""MySQL access with SQLAlchemy (the ORM builds safe, parameterised queries = prepared statements)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


def _fix_url(url: str) -> str:
    """Clean the URL and make sure MySQL uses the pymysql driver."""
    url = url.strip().strip('"').strip("'")
    if url.startswith("mysql://"):
        url = "mysql+pymysql://" + url[len("mysql://"):]
    elif url.startswith("mysql+mysqldb://"):
        url = "mysql+pymysql://" + url[len("mysql+mysqldb://"):]
    return url


DATABASE_URL = _fix_url(settings.DATABASE_URL)
_is_sqlite = DATABASE_URL.startswith("sqlite")
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,                      # drops dead connections (cloud DBs close idle ones)
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)