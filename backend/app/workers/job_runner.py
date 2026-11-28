"""Background JobRunner abstraction and ThreadPool implementation."""

from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.db.session import SessionLocal
from backend.app.models.candidate import Candidate
from backend.app.services.ingest.extractor import extract_text
from backend.app.services.parse.parser import CVParserService
from backend.app.services.normalize.normalizer import normalize_candidate_profile
from backend.app.services.normalize.duplicates import find_fuzzy_duplicate
from backend.app.llm import get_llm_provider


class JobRunner(ABC):
    """Abstract interface for background candidate processing pipelines."""

    @abstractmethod
    def submit_candidate_task(self, candidate_id: int) -> None:
        """Enqueues candidate for extraction, parsing, and normalization."""
        pass

    @abstractmethod
    def shutdown(self, wait: bool = True) -> None:
        """Shuts down background workers cleanly."""
        pass


def process_single_candidate(candidate_id: int) -> None:
    """Processes a single candidate CV file from storage to structured profile.
    
    Safe execution: Errors in one candidate never crash the worker or affect other candidates.
    """
    db: Session = SessionLocal()
    try:
        candidate: Optional[Candidate] = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            logger.error(f"Worker candidate_id={candidate_id} not found in database.")
            return

        logger.info(f"Worker starting processing candidate {candidate_id} ({candidate.source_filename})")

        # 1. Extraction Stage
        candidate.status = "extracting"
        db.commit()

        file_path = Path(candidate.stored_path)
        if not file_path.exists():
            candidate.status = "failed"
            candidate.error_message = f"Stored file not found on disk: {file_path}"
            db.commit()
            return

        raw_text, review_reason = extract_text(file_path)
        candidate.raw_text = raw_text

        if review_reason:
            candidate.status = "needs_review"
            candidate.error_message = review_reason
            db.commit()
            logger.warning(
                f"Candidate {candidate_id} flagged for review during extraction: {review_reason}"
            )
            # If text is completely empty, stop here
            if not raw_text or len(raw_text.strip()) < 50:
                return

        # 2. Parsing Stage
        candidate.status = "parsing"
        db.commit()

        llm_provider = get_llm_provider()
        parser_service = CVParserService(llm_provider)

        identity, profile, confidence, issues = parser_service.parse(raw_text)

        # 3. Normalization Stage (Skills mapping + Overlapping experience months)
        profile = normalize_candidate_profile(profile, db=db)

        # 4. Fuzzy duplicate detection within the same job
        fuzzy_dup_id = find_fuzzy_duplicate(
            db=db,
            job_id=candidate.job_id,
            identity=identity,
            current_candidate_id=candidate.id,
        )
        if fuzzy_dup_id:
            candidate.duplicate_of = fuzzy_dup_id

        # Update candidate record
        candidate.identity = identity.model_dump()
        candidate.profile = profile.model_dump()
        candidate.parse_confidence = confidence

        # Confidence evaluation
        if confidence < settings.PARSE_CONFIDENCE_THRESHOLD:
            candidate.status = "needs_review"
            issue_msg = "; ".join(issues) if issues else "Low completeness score"
            candidate.error_message = f"Confidence {confidence:.2f} < {settings.PARSE_CONFIDENCE_THRESHOLD:.2f}: {issue_msg}"
        else:
            if candidate.status != "needs_review":
                candidate.status = "done"
                candidate.error_message = None

        db.commit()

        # 5. Initial Scoring Stage (Method C)
        try:
            from backend.app.models.job import Job
            from backend.app.services.scoring.engine import score_candidate_with_method

            job = db.query(Job).filter(Job.id == candidate.job_id).first()
            if job:
                score_candidate_with_method(
                    db=db,
                    job=job,
                    candidate=candidate,
                    method="C",
                    blind_mode=job.blind_mode,
                )
        except Exception as score_exc:
            logger.warning(f"Initial scoring failed for candidate {candidate_id}: {score_exc}")

        logger.info(
            f"Successfully processed candidate {candidate_id}: status={candidate.status}, confidence={confidence:.2f}"
        )

    except Exception as exc:
        logger.exception(f"Unhandled error processing candidate {candidate_id}: {exc}")
        try:
            db.rollback()
            cand_err = db.query(Candidate).filter(Candidate.id == candidate_id).first()
            if cand_err:
                cand_err.status = "failed"
                cand_err.error_message = f"Processing exception: {str(exc)}"
                db.commit()
        except Exception as db_exc:
            logger.error(f"Failed to record error status for candidate {candidate_id}: {db_exc}")
    finally:
        db.close()


class ThreadPoolJobRunner(JobRunner):
    """Thread-pool based JobRunner implementation for local/MVP background processing."""

    def __init__(self, max_workers: int = settings.MAX_WORKER_THREADS):
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="cv_worker",
        )
        self._is_shutdown = False
        logger.info(f"Initialized ThreadPoolJobRunner with {self.max_workers} worker threads")

    def submit_candidate_task(self, candidate_id: int) -> None:
        if self._is_shutdown:
            # Recreate executor if previously shutdown
            self.executor = ThreadPoolExecutor(
                max_workers=self.max_workers,
                thread_name_prefix="cv_worker",
            )
            self._is_shutdown = False
        self.executor.submit(process_single_candidate, candidate_id)

    def shutdown(self, wait: bool = True) -> None:
        self._is_shutdown = True
        self.executor.shutdown(wait=wait)


# Global job runner instance
runner_instance: Optional[ThreadPoolJobRunner] = None


def get_job_runner() -> JobRunner:
    """Returns the application JobRunner singleton, recreating if shutdown."""
    global runner_instance
    if runner_instance is None or runner_instance._is_shutdown:
        runner_instance = ThreadPoolJobRunner(settings.MAX_WORKER_THREADS)
    return runner_instance


def reset_job_runner() -> None:
    """Resets the runner singleton (useful in test teardown)."""
    global runner_instance
    if runner_instance:
        runner_instance.shutdown(wait=False)
    runner_instance = None
