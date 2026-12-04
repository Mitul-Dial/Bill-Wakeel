"""SQLAlchemy declarative base and shared database utilities."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base ORM model class."""
