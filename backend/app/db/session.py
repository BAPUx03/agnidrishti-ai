from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from app.core.config import get_settings

settings = get_settings()
_engine_options = {"pool_pre_ping": True, "connect_args": {"connect_timeout": 5}}
# Supabase/Vercel transaction-pooler connections (port 6543) do not support
# server-side prepared statements and should not retain serverless connections.
if ":6543/" in settings.database_url:
    _engine_options["poolclass"] = NullPool
    _engine_options["connect_args"]["prepare_threshold"] = None
engine = create_engine(settings.database_url, **_engine_options)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_database() -> None:
    from app.db.base import Base
    from app.db.models import ThermalDetection  # noqa: F401
    Base.metadata.create_all(bind=engine)
