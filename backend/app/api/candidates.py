"""Candidate management, file uploads, progress tracking, and detail endpoints."""

import os
from pathlib import Path
from typing import List, Optional
import uuid
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.db.session import get_db
from backend.app.models.candidate import Candidate
from backend.app.models.decision import Decision
from backend.app.models.job import Job
from backend.app.models.user import User
from backend.app.schemas.candidate import (
    CandidateListOut,
    CandidateOut,
    CandidateProfileUpdate,
    FileProgressItem,
    UploadProgressResponse,
)
from backend.app.schemas.decision import DecisionCreate, DecisionOut
from backend.app.schemas.profile import CandidateProfile, Identity
from backend.app.schemas.score import ScoreOut
from backend.app.services.audit.audit_service import log_audit_event
from backend.app.services.scoring.anonymize import redact_text_identity
from backend.app.services.ingest.validator import (
    sanitize_filename,
    validate_file_bytes,
    safe_extract_zip,
)
from backend.app.services.normalize.duplicates import find_exact_duplicate_by_hash
from backend.app.api.deps import get_current_admin
from backend.app.workers.job_runner import get_job_runner

router = APIRouter(tags=["candidates"])


def _format_candidate_label(candidate: Candidate, blind_mode: bool, dec_status: str = "new") -> str:
    """Returns 'Candidate #ID' in blind mode unless shortlisted/interviewed, otherwise candidate's real name."""
    if blind_mode and dec_status not in ["shortlisted", "interview"]:
        return f"Candidate #{candidate.id}"
    if candidate.identity and isinstance(candidate.identity, dict):
        name = candidate.identity.get("name")
        if name and name.strip():
            return name.strip()
    return f"Candidate #{candidate.id}"


def _build_candidate_out(candidate: Candidate, is_blind: bool, db: Session) -> CandidateOut:
    """Constructs CandidateOut schema with consistent blind mode masking, decision status, and scores."""
    latest_decision = (
        db.query(Decision)
        .filter(Decision.candidate_id == candidate.id)
        .order_by(Decision.id.desc())
        .first()
    )
    dec_status = latest_decision.status if latest_decision else "new"
    dec_note = latest_decision.note if latest_decision else ""

    display_label = _format_candidate_label(candidate, is_blind, dec_status)
    identity_data = Identity.model_validate(candidate.identity or {})
    profile_data = CandidateProfile.model_validate(candidate.profile or {})
    scores_data = [ScoreOut.model_validate(s) for s in candidate.scores]

    effective_blind = bool(is_blind and dec_status not in ["shortlisted", "interview"])
    redacted_raw = redact_text_identity(candidate.raw_text or "", identity_data)

    return CandidateOut(
        id=candidate.id,
        job_id=candidate.job_id,
        source_filename=candidate.source_filename,
        status=candidate.status,
        error_message=candidate.error_message,
        parse_confidence=candidate.parse_confidence,
        duplicate_of=candidate.duplicate_of,
        identity=identity_data,
        profile=profile_data,
        raw_text=candidate.raw_text,
        redacted_raw_text=redacted_raw,
        created_at=candidate.created_at,
        display_label=display_label,
        decision=dec_status,
        decision_note=dec_note,
        scores=scores_data,
        is_blind=effective_blind,
    )


@router.post(
    "/jobs/{job_id}/uploads",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload CVs in bulk (PDF, DOCX, or ZIP archive)",
)
async def upload_job_cvs(
    job_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Bulk uploads CV files or a ZIP archive for a job and enqueues them for background processing."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files uploaded",
        )

    batch_id = str(uuid.uuid4())
    job_upload_dir = settings.UPLOAD_DIR / str(job_id)
    job_upload_dir.mkdir(parents=True, exist_ok=True)

    prepared_files = []  # list of (filename, file_path, file_hash)

    for upload in files:
        content = await upload.read()
        filename = sanitize_filename(upload.filename or "unknown_cv")
        try:
            file_type, file_hash = validate_file_bytes(content, filename)
        except ValueError as val_err:
            logger.warning(f"File validation rejected {filename}: {val_err}")
            continue

        if file_type == "zip":
            # Extract zip
            extracted = safe_extract_zip(
                zip_bytes=content,
                target_dir=job_upload_dir,
                max_files=settings.MAX_FILES_PER_UPLOAD,
            )
            prepared_files.extend(extracted)
        else:
            # Single PDF or DOCX
            target_path = job_upload_dir / f"{uuid.uuid4().hex[:8]}_{filename}"
            with open(target_path, "wb") as f:
                f.write(content)
            prepared_files.append((filename, target_path, file_hash))

    if len(prepared_files) > settings.MAX_FILES_PER_UPLOAD:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Total uploaded files ({len(prepared_files)}) exceeds limit of {settings.MAX_FILES_PER_UPLOAD}",
        )

    runner = get_job_runner()
    enqueued_candidates = []

    for orig_name, stored_p, f_hash in prepared_files:
        # Check exact duplicate by hash within this job
        exact_dup_id = find_exact_duplicate_by_hash(db, job_id, f_hash)

        candidate = Candidate(
            job_id=job_id,
            source_filename=orig_name,
            stored_path=str(stored_p),
            file_hash=f_hash,
            status="queued",
            duplicate_of=exact_dup_id,
        )
        db.add(candidate)
        db.commit()
        db.refresh(candidate)

        # Enqueue background pipeline task
        runner.submit_candidate_task(candidate.id)
        enqueued_candidates.append(candidate.id)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="UPLOAD_CVS",
        entity_type="job",
        entity_id=job_id,
        new_value={
            "batch_id": batch_id,
            "uploaded_count": len(enqueued_candidates),
            "candidate_ids": enqueued_candidates,
        },
    )

    return {
        "batch_id": batch_id,
        "job_id": job_id,
        "files_uploaded": len(enqueued_candidates),
        "candidate_ids": enqueued_candidates,
    }


@router.get(
    "/jobs/{job_id}/progress",
    response_model=UploadProgressResponse,
    summary="Get upload and processing progress counts for a job",
)
def get_job_progress(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Returns live processing status and progress per file for the upload monitoring UI."""
    candidates = (
        db.query(Candidate)
        .filter(Candidate.job_id == job_id)
        .order_by(Candidate.id.asc())
        .all()
    )

    counts = {
        "queued": 0,
        "extracting": 0,
        "parsing": 0,
        "scoring": 0,
        "done": 0,
        "needs_review": 0,
        "failed": 0,
    }

    files_list = []
    for c in candidates:
        counts[c.status] = counts.get(c.status, 0) + 1
        files_list.append(
            FileProgressItem(
                id=c.id,
                filename=c.source_filename,
                status=c.status,
                error_message=c.error_message,
                duplicate_of=c.duplicate_of,
                parse_confidence=c.parse_confidence,
            )
        )

    return UploadProgressResponse(
        job_id=job_id,
        total_files=len(candidates),
        counts=counts,
        files=files_list,
    )


@router.get(
    "/jobs/{job_id}/candidates",
    response_model=List[CandidateListOut],
    summary="List candidates for a job with filtering and blind mode support",
)
def list_candidates(
    job_id: int,
    status_filter: Optional[str] = Query(None, alias="status"),
    skill_filter: Optional[str] = Query(None, alias="skill"),
    blind: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Retrieves candidates for a job with optional filtering and blind mode support."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    is_blind = job.blind_mode if blind is None else blind

    query = db.query(Candidate).filter(Candidate.job_id == job_id)
    if status_filter:
        query = query.filter(Candidate.status == status_filter)

    candidates = query.order_by(Candidate.id.desc()).all()
    results = []

    for c in candidates:
        profile_obj = CandidateProfile.model_validate(c.profile or {})
        
        # Skill filter
        if skill_filter:
            sf_lower = skill_filter.lower().strip()
            if not any(sf_lower in s.lower() for s in profile_obj.skills):
                continue

        # Latest decision
        latest_decision = (
            db.query(Decision.status)
            .filter(Decision.candidate_id == c.id)
            .order_by(Decision.id.desc())
            .first()
        )
        dec_status = latest_decision[0] if latest_decision else "new"

        # Identity handling under blind mode
        display_label = _format_candidate_label(c, is_blind, dec_status)
        identity_out = None
        if not is_blind or dec_status in ["shortlisted", "interview"]:
            identity_out = Identity.model_validate(c.identity or {})

        results.append(
            CandidateListOut(
                id=c.id,
                job_id=c.job_id,
                source_filename=c.source_filename,
                status=c.status,
                error_message=c.error_message,
                parse_confidence=c.parse_confidence,
                duplicate_of=c.duplicate_of,
                display_label=display_label,
                identity=identity_out,
                profile=profile_obj,
                created_at=c.created_at,
                decision=dec_status,
            )
        )

    return results


@router.get(
    "/candidates/{candidate_id}",
    response_model=CandidateOut,
    summary="Get candidate profile and details",
)
def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Retrieves comprehensive candidate information including raw text and profile."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate {candidate_id} not found",
        )

    job = db.query(Job).filter(Job.id == candidate.job_id).first()
    is_blind = job.blind_mode if job else True
    return _build_candidate_out(candidate, is_blind, db)


@router.patch(
    "/candidates/{candidate_id}/profile",
    response_model=CandidateOut,
    summary="Update candidate profile (HR manual verification and edit)",
)
def update_candidate_profile(
    candidate_id: int,
    update_data: CandidateProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Allows HR officers to manually correct extracted profiles. Sets verified_by_hr=True and records audit event."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate {candidate_id} not found",
        )

    old_profile = candidate.profile
    old_identity = candidate.identity

    if update_data.identity is not None:
        candidate.identity = update_data.identity.model_dump()

    if update_data.profile is not None:
        prof_dict = update_data.profile.model_dump()
        prof_dict["verified_by_hr"] = True
        candidate.profile = prof_dict

    db.commit()
    db.refresh(candidate)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="UPDATE_CANDIDATE_PROFILE",
        entity_type="candidate",
        entity_id=candidate.id,
        old_value={"profile": old_profile, "identity": old_identity},
        new_value={"profile": candidate.profile, "identity": candidate.identity},
    )

    job = db.query(Job).filter(Job.id == candidate.job_id).first()
    is_blind = job.blind_mode if job else True
    return _build_candidate_out(candidate, is_blind, db)


@router.post(
    "/candidates/{candidate_id}/decision",
    response_model=DecisionOut,
    summary="Record or update HR recruitment decision",
)
def record_candidate_decision(
    candidate_id: int,
    decision_in: DecisionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Submits or updates an HR decision (shortlisted, interview, not_shortlisted) with notes."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate {candidate_id} not found",
        )

    decision = Decision(
        candidate_id=candidate.id,
        status=decision_in.status,
        note=decision_in.note or "",
        decided_by=current_user.id,
    )
    db.add(decision)
    db.commit()
    db.refresh(decision)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="RECORD_DECISION",
        entity_type="candidate",
        entity_id=candidate.id,
        new_value={"decision": decision_in.status, "note": decision_in.note},
    )

    return decision


@router.post(
    "/candidates/{candidate_id}/retry",
    response_model=CandidateOut,
    summary="Retry candidate ingestion and processing pipeline",
)
def retry_candidate_processing(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Re-enqueues a candidate (e.g. if extraction or parsing failed or needs review)."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate {candidate_id} not found",
        )

    candidate.status = "queued"
    candidate.error_message = None
    db.commit()
    db.refresh(candidate)

    runner = get_job_runner()
    runner.submit_candidate_task(candidate.id)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="RETRY_CANDIDATE",
        entity_type="candidate",
        entity_id=candidate.id,
        new_value={"status": "queued"},
    )

    job = db.query(Job).filter(Job.id == candidate.job_id).first()
    is_blind = job.blind_mode if job else True
    return _build_candidate_out(candidate, is_blind, db)


@router.get(
    "/candidates/{candidate_id}/file",
    summary="Download or view original candidate CV file",
)
def get_candidate_file(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Streams original uploaded CV file (PDF or DOCX)."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate {candidate_id} not found",
        )

    file_path = Path(candidate.stored_path)
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on storage disk",
        )

    media_type = "application/pdf" if file_path.suffix.lower() == ".pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(
        path=str(file_path),
        filename=candidate.source_filename,
        media_type=media_type,
    )


@router.delete(
    "/candidates/{candidate_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete candidate and purge file and profile data",
)
def delete_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Purges candidate, removes original file from disk, and records audit event."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate {candidate_id} not found",
        )

    file_path = Path(candidate.stored_path)
    if file_path.exists():
        try:
            os.remove(file_path)
        except Exception as e:
            logger.warning(f"Failed to delete file {file_path}: {e}")

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="DELETE_CANDIDATE",
        entity_type="candidate",
        entity_id=candidate.id,
        old_value={"filename": candidate.source_filename, "job_id": candidate.job_id},
    )

    db.delete(candidate)
    db.commit()
    return None
