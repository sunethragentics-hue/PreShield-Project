"""Observation ingestion service."""

import logging
from uuid import UUID
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session
from backend.app.core.errors import (
    AppException,
    DatabaseUnavailableException,
    DuplicateEntityException,
)
from backend.app.models.observation import (
    Observation,
    ObservationBatchCreateResponse,
    ObservationBatchRequest,
    ObservationCreateResponse,
)
from backend.app.services.observation_repository import ObservationRepository

logger = logging.getLogger("pre-shield")


class ObservationService:
    """Service layer orchestrating observation validation and persistence.

    Architectural Rule:
    This service is strictly responsible for ingestion integrity and persistence.
    It contains zero analytical, predictive, or source-discriminating logic.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ObservationRepository(db)

    def ingest_single(self, observation: Observation) -> ObservationCreateResponse:
        """Ingest and persist a single validated canonical observation.

        Args:
            observation: Validated canonical Observation contract.

        Returns:
            ObservationCreateResponse with accepted status and UUID.

        Raises:
            DuplicateEntityException: If the observation_id already exists.
            DatabaseUnavailableException: If the database is unreachable.
        """
        existing = self.repo.get_by_id(observation.observation_id)
        if existing:
            logger.warning(
                "Duplicate observation rejected",
                extra={"observation_id": str(observation.observation_id)},
            )
            raise DuplicateEntityException(
                message=f"Observation with ID '{observation.observation_id}' already exists.",
                details={"observation_id": str(observation.observation_id)},
            )

        try:
            self.repo.create(observation)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning(
                "Integrity conflict during observation persistence",
                extra={"observation_id": str(observation.observation_id)},
            )
            raise DuplicateEntityException(
                message=f"Observation with ID '{observation.observation_id}' already exists.",
                details={"observation_id": str(observation.observation_id)},
            ) from exc
        except OperationalError as exc:
            self.db.rollback()
            logger.error("Database connection failure during observation ingestion", exc_info=True)
            raise DatabaseUnavailableException(
                "Database service unavailable while persisting observation."
            ) from exc
        except Exception:
            self.db.rollback()
            logger.error("Unexpected error during observation persistence", exc_info=True)
            raise

        logger.info(
            "Observation accepted",
            extra={
                "observation_id": str(observation.observation_id),
                "site_id": observation.site_id,
                "parameter": observation.parameter.value,
            },
        )

        return ObservationCreateResponse(
            status="accepted",
            observation_id=observation.observation_id,
        )

    def ingest_batch(self, batch_request: ObservationBatchRequest) -> ObservationBatchCreateResponse:
        """Ingest and persist a batch of validated canonical observations.

        Args:
            batch_request: Request containing list of canonical observations.

        Returns:
            ObservationBatchCreateResponse with accepted status, count, and UUID list.

        Raises:
            AppException: If the batch payload is empty.
            DuplicateEntityException: If duplicate IDs are present or exist in DB.
            DatabaseUnavailableException: If the database is unreachable.
        """
        observations = batch_request.observations
        if not observations:
            raise AppException(
                message="Observation batch cannot be empty.",
                error_code="EMPTY_BATCH",
                status_code=400,
            )

        # Check for duplicates within the submitted batch
        seen_ids: set[UUID] = set()
        for obs in observations:
            if obs.observation_id in seen_ids:
                logger.warning(
                    "Duplicate observation ID within batch payload",
                    extra={"observation_id": str(obs.observation_id)},
                )
                raise DuplicateEntityException(
                    message=f"Duplicate observation ID '{obs.observation_id}' found in batch payload.",
                    details={"observation_id": str(obs.observation_id)},
                )
            seen_ids.add(obs.observation_id)

        # Verify against existing database records
        for obs in observations:
            existing = self.repo.get_by_id(obs.observation_id)
            if existing:
                logger.warning(
                    "Duplicate observation in batch already in database",
                    extra={"observation_id": str(obs.observation_id)},
                )
                raise DuplicateEntityException(
                    message=f"Observation with ID '{obs.observation_id}' already exists.",
                    details={"observation_id": str(obs.observation_id)},
                )

        try:
            self.repo.create_batch(observations)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            logger.warning("Integrity conflict during batch observation persistence", exc_info=True)
            raise DuplicateEntityException(
                message="One or more observations in the batch conflict with existing records."
            ) from exc
        except OperationalError as exc:
            self.db.rollback()
            logger.error("Database connection failure during batch ingestion", exc_info=True)
            raise DatabaseUnavailableException(
                "Database service unavailable while persisting batch."
            ) from exc
        except Exception:
            self.db.rollback()
            logger.error("Unexpected error during batch observation persistence", exc_info=True)
            raise

        logger.info(
            "Batch observations accepted",
            extra={"count": len(observations)},
        )

        return ObservationBatchCreateResponse(
            status="accepted",
            count=len(observations),
            observation_ids=[obs.observation_id for obs in observations],
        )
