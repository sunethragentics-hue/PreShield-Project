"""Database initialization utility for development and test environments."""

import logging
from sqlalchemy import Engine
from backend.app.database.session import Base, engine
# Import all models to ensure they are registered with Base.metadata
from backend.app.models.baseline_profile_db import BaselineProfileDB  # noqa: F401
from backend.app.models.baseline_version_db import BaselineVersionDB  # noqa: F401
from backend.app.models.observation_db import ObservationDB  # noqa: F401


logger = logging.getLogger("pre-shield")


def init_db(bind_engine: Engine | None = None) -> None:
    """Create all registered database tables if they do not already exist.

    Args:
        bind_engine: Optional SQLAlchemy Engine. Defaults to application engine.
    """
    target_engine = bind_engine or engine
    logger.info("Initializing database tables via SQLAlchemy metadata")
    Base.metadata.create_all(bind=target_engine)
    logger.info("Database initialization complete")
