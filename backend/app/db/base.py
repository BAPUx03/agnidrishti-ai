from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base for relational and PostGIS-ready persistence models."""
